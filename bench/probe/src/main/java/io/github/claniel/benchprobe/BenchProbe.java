package io.github.claniel.benchprobe;

import org.bukkit.Bukkit;
import org.bukkit.GameRule;
import org.bukkit.World;
import org.bukkit.command.Command;
import org.bukkit.command.CommandSender;
import org.bukkit.command.ConsoleCommandSender;
import org.bukkit.entity.Player;
import org.bukkit.event.EventHandler;
import org.bukkit.event.Listener;
import org.bukkit.event.entity.PlayerDeathEvent;
import org.bukkit.event.inventory.InventoryMoveItemEvent;
import org.bukkit.event.player.PlayerJoinEvent;
import org.bukkit.event.world.ChunkLoadEvent;
import org.bukkit.plugin.java.JavaPlugin;
import org.bukkit.potion.PotionEffect;
import org.bukkit.potion.PotionEffectType;

import java.util.HashMap;
import java.util.Locale;
import java.util.Map;

/**
 * Benchmark probe. Records how long every server tick takes and drives the
 * repeatable workloads (moving players, mob pens, item drops, hoppers,
 * redstone, TNT) that the harness asks for over the console.
 *
 * It only reacts to console commands, so it is harmless on a real server,
 * but it is meant for throwaway test servers.
 */
public final class BenchProbe extends JavaPlugin implements Listener {

    static BenchProbe instance;

    final Recorder recorder = new Recorder(this);
    Workloads workloads;
    boolean paper;
    long mainThreadId;
    volatile long newChunks;
    private Listener moveListener;

    @Override
    public void onEnable() {
        instance = this;
        mainThreadId = Thread.currentThread().getId();
        paper = classExists("com.destroystokyo.paper.event.server.ServerTickEndEvent");
        workloads = new Workloads(this);
        getServer().getPluginManager().registerEvents(this, this);
        if (paper) {
            getServer().getPluginManager().registerEvents(new PaperTicks(recorder), this);
        }
        // Counts ticks on every platform (Spigot has no tick end event).
        getServer().getScheduler().runTaskTimer(this, recorder::onSchedulerTick, 1L, 1L);
        getServer().getScheduler().runTaskTimer(this, recorder::sample, 20L, 20L);
        getLogger().info("BENCH-READY paper=" + paper + " gamerules=" + gameRuleNames());
    }

    @Override
    public void onDisable() {
        if (workloads != null) {
            workloads.stop();
        }
    }

    static boolean classExists(String name) {
        try {
            Class.forName(name);
            return true;
        } catch (ClassNotFoundException e) {
            return false;
        }
    }

    @Override
    public boolean onCommand(CommandSender sender, Command command, String label, String[] args) {
        if (!(sender instanceof ConsoleCommandSender)) {
            sender.sendMessage("BenchProbe only takes commands from the console.");
            return true;
        }
        if (args.length == 0) {
            return false;
        }
        Map<String, String> params = new HashMap<>();
        for (int i = 2; i < args.length; i++) {
            int eq = args[i].indexOf('=');
            if (eq > 0) {
                params.put(args[i].substring(0, eq).toLowerCase(Locale.ROOT), args[i].substring(eq + 1));
            }
        }
        switch (args[0].toLowerCase(Locale.ROOT)) {
            case "workload" -> {
                if (args.length < 2) {
                    return false;
                }
                workloads.start(args[1].toLowerCase(Locale.ROOT), params);
            }
            case "measure" -> {
                if (args.length >= 2 && args[1].equalsIgnoreCase("start")) {
                    recorder.start();
                    getLogger().info("BENCH-MEASURING");
                } else if (args.length >= 3 && args[1].equalsIgnoreCase("stop")) {
                    recorder.stopAndSave(args[2]);
                } else {
                    return false;
                }
            }
            case "status" -> {
                int players = Bukkit.getOnlinePlayers().size();
                int entities = 0;
                int chunks = 0;
                for (World w : Bukkit.getWorlds()) {
                    entities += w.getEntities().size();
                    chunks += w.getLoadedChunks().length;
                }
                getLogger().info("BENCH-STATUS players=" + players + " entities=" + entities
                        + " chunks=" + chunks + " newChunks=" + newChunks);
            }
            case "listener" -> {
                boolean on = args.length < 2 || args[1].equalsIgnoreCase("on");
                if (on && moveListener == null) {
                    // Stands in for a protection or shop plugin that watches hopper moves.
                    moveListener = new MoveListener();
                    getServer().getPluginManager().registerEvents(moveListener, this);
                }
                getLogger().info("BENCH-LISTENER " + (moveListener != null));
            }
            default -> {
                return false;
            }
        }
        return true;
    }

    @EventHandler
    public void onJoin(PlayerJoinEvent event) {
        Player p = event.getPlayer();
        if (!p.getName().startsWith("bot")) {
            return;
        }
        protect(p);
        getLogger().info("BENCH-JOIN " + p.getName());
    }

    static void protect(Player p) {
        PotionEffectType resistance = PotionEffectType.RESISTANCE;
        PotionEffectType saturation = PotionEffectType.SATURATION;
        // Resistance V blocks all normal damage, so bots stay alive while mobs still chase them.
        p.addPotionEffect(new PotionEffect(resistance, PotionEffect.INFINITE_DURATION, 4, false, false));
        p.addPotionEffect(new PotionEffect(saturation, PotionEffect.INFINITE_DURATION, 0, false, false));
    }

    @EventHandler
    public void onDeath(PlayerDeathEvent event) {
        Player p = event.getEntity();
        getServer().getScheduler().runTaskLater(this, () -> {
            if (p.isOnline() && p.isDead()) {
                p.spigot().respawn();
            }
            protect(p);
        }, 2L);
    }

    @EventHandler
    public void onChunkLoad(ChunkLoadEvent event) {
        if (event.isNewChunk()) {
            newChunks++;
        }
    }

    /** Sets a game rule by any of its names (1.21.11 renamed many rules). */
    @SuppressWarnings({"unchecked", "rawtypes"})
    static void gameRule(World world, Object value, String... names) {
        for (GameRule rule : GameRule.values()) {
            for (String n : names) {
                String rn = rule.getName();
                if (rn.equalsIgnoreCase(n) || rn.equalsIgnoreCase("minecraft:" + n)) {
                    world.setGameRule(rule, value);
                    return;
                }
            }
        }
        instance.getLogger().warning("BENCH-WARN no game rule named " + String.join("/", names));
    }

    static String gameRuleNames() {
        StringBuilder sb = new StringBuilder();
        for (GameRule<?> rule : GameRule.values()) {
            String n = rule.getName();
            if (n.toLowerCase(Locale.ROOT).contains("spawn") || n.toLowerCase(Locale.ROOT).contains("daylight")
                    || n.toLowerCase(Locale.ROOT).contains("time") || n.toLowerCase(Locale.ROOT).contains("weather")) {
                sb.append(n).append(',');
            }
        }
        return sb.toString();
    }

    static final class MoveListener implements Listener {
        long seen;

        @EventHandler
        public void onMove(InventoryMoveItemEvent event) {
            seen++;
        }
    }
}
