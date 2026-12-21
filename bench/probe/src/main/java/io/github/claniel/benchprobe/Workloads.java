package io.github.claniel.benchprobe;

import org.bukkit.Bukkit;
import org.bukkit.Chunk;
import org.bukkit.Difficulty;
import org.bukkit.GameMode;
import org.bukkit.Location;
import org.bukkit.Material;
import org.bukkit.World;
import org.bukkit.block.Block;
import org.bukkit.block.BlockFace;
import org.bukkit.block.data.BlockData;
import org.bukkit.block.data.Directional;
import org.bukkit.entity.Ageable;
import org.bukkit.entity.Cow;
import org.bukkit.entity.Chicken;
import org.bukkit.entity.Entity;
import org.bukkit.entity.ExperienceOrb;
import org.bukkit.entity.Husk;
import org.bukkit.entity.LivingEntity;
import org.bukkit.entity.Pig;
import org.bukkit.entity.Player;
import org.bukkit.entity.Sheep;
import org.bukkit.entity.TNTPrimed;
import org.bukkit.entity.Villager;
import org.bukkit.entity.Zombie;
import org.bukkit.inventory.InventoryHolder;
import org.bukkit.inventory.ItemStack;
import org.bukkit.scheduler.BukkitTask;

import java.util.ArrayList;
import java.util.Comparator;
import java.util.List;
import java.util.Map;
import java.util.Random;
import java.util.concurrent.CompletableFuture;
import java.util.function.Consumer;

/**
 * Repeatable workloads. Every workload is deterministic: fixed positions,
 * fixed random seed, fixed rates. Players are the harness bots, sorted by name.
 */
final class Workloads {
    private static final int SKY = 200;
    private final BenchProbe plugin;
    private final List<BukkitTask> tasks = new ArrayList<>();
    private final Random random = new Random(42);
    private long tick;

    Workloads(BenchProbe plugin) {
        this.plugin = plugin;
    }

    void stop() {
        tasks.forEach(BukkitTask::cancel);
        tasks.clear();
    }

    private World world() {
        return Bukkit.getWorlds().get(0);
    }

    private List<Player> bots() {
        List<Player> list = new ArrayList<>();
        for (Player p : Bukkit.getOnlinePlayers()) {
            if (p.getName().startsWith("bot")) {
                list.add(p);
            }
        }
        list.sort(Comparator.comparing(Player::getName));
        return list;
    }

    private static int num(Map<String, String> p, String key, int def) {
        String v = p.get(key);
        return v == null ? def : Integer.parseInt(v);
    }

    private static double dbl(Map<String, String> p, String key, double def) {
        String v = p.get(key);
        return v == null ? def : Double.parseDouble(v);
    }

    private void every(long period, Runnable r) {
        tasks.add(Bukkit.getScheduler().runTaskTimer(plugin, r, 1L, period));
    }

    private void night(World w, boolean spawning) {
        BenchProbe.gameRule(w, false, "doDaylightCycle", "advance_time");
        BenchProbe.gameRule(w, false, "doWeatherCycle", "advance_weather");
        BenchProbe.gameRule(w, spawning, "doMobSpawning", "spawn_mobs");
        w.setTime(18000);
        w.setStorm(false);
        w.setThundering(false);
        if (w.getDifficulty() == Difficulty.PEACEFUL) {
            w.setDifficulty(Difficulty.EASY);
        }
    }

    /** Base position i of n on a circle around 0,0. */
    private static int[] base(int i, int n, int radius) {
        double a = 2 * Math.PI * i / Math.max(n, 1);
        return new int[]{(int) Math.round(Math.cos(a) * radius), (int) Math.round(Math.sin(a) * radius)};
    }

    private void teleport(Player p, Location loc) {
        if (plugin.paper) {
            p.teleportAsync(loc);
        } else {
            p.teleport(loc);
        }
    }

    private void withChunk(World w, int x, int z, Consumer<Chunk> action) {
        if (plugin.paper) {
            CompletableFuture<Chunk> f = w.getChunkAtAsync(x >> 4, z >> 4);
            f.thenAccept(c -> Bukkit.getScheduler().runTask(plugin, () -> action.accept(c)));
        } else {
            action.accept(w.getChunkAt(x >> 4, z >> 4));
        }
    }

    void start(String name, Map<String, String> p) {
        stop();
        tick = 0;
        World w = world();
        List<Player> bots = bots();
        switch (name) {
            case "explore" -> explore(w, bots, p);
            case "survival" -> survival(w, bots, p);
            case "mixed" -> {
                int half = bots.size() / 2;
                explore(w, bots.subList(0, half), p);
                survival(w, bots.subList(half, bots.size()), p);
            }
            case "farm" -> farm(w, bots, p);
            case "town" -> town(w, bots, p);
            case "drops" -> drops(w, bots, p);
            case "hoppers" -> hoppers(w, bots, p);
            case "redstone" -> redstone(w, bots, p);
            case "tnt" -> tnt(w, bots, p);
            case "idle" -> night(w, false);
            default -> {
                plugin.getLogger().warning("BENCH-ERROR unknown workload " + name);
                return;
            }
        }
        plugin.getLogger().info("BENCH-WORKLOAD " + name + " bots=" + bots.size());
    }

    // Players fly outwards in straight lines, so the server must generate and send new chunks.
    private void explore(World w, List<Player> bots, Map<String, String> p) {
        double speed = dbl(p, "speed", 8.0);
        int y = num(p, "y", 180);
        int n = bots.size();
        if (!p.containsKey("keepnight")) {
            night(w, true);
        }
        for (Player b : bots) {
            b.setGameMode(GameMode.SURVIVAL);
            b.setAllowFlight(true);
            b.setFlying(true);
            teleport(b, new Location(w, 0.5, y, 0.5));
        }
        final long[] steps = {0};
        every(10L, () -> {
            steps[0]++;
            double dist = speed * steps[0] * 0.5;
            for (int i = 0; i < n; i++) {
                Player b = bots.get(i);
                if (!b.isOnline()) {
                    continue;
                }
                double a = 2 * Math.PI * i / n + 0.3;
                Location loc = new Location(w, Math.cos(a) * dist + 0.5, y, Math.sin(a) * dist + 0.5);
                loc.setYaw((float) Math.toDegrees(a) - 90f);
                b.setFlying(true);
                teleport(b, loc);
            }
        });
    }

    // Players stand on the ground at night with natural mob spawning on.
    private void survival(World w, List<Player> bots, Map<String, String> p) {
        int radius = num(p, "radius", 200);
        night(w, true);
        int n = bots.size();
        for (int i = 0; i < n; i++) {
            Player b = bots.get(i);
            int[] xz = base(i, n, radius);
            b.setGameMode(GameMode.SURVIVAL);
            b.setFlying(false);
            b.setAllowFlight(true);
            teleport(b, new Location(w, xz[0] + 0.5, SKY, xz[1] + 0.5));
            withChunk(w, xz[0], xz[1], c -> {
                int gy = w.getHighestBlockYAt(xz[0], xz[1]);
                Block top = w.getBlockAt(xz[0], gy, xz[1]);
                if (top.isLiquid()) {
                    top.setType(Material.STONE, false);
                }
                b.setFlying(false);
                b.setAllowFlight(false);
                teleport(b, new Location(w, xz[0] + 0.5, gy + 1, xz[1] + 0.5));
            });
        }
    }

    /** Puts every bot on a small glass platform in the sky at its base and runs builder there. */
    private void skyBases(World w, List<Player> bots, int radius, BaseBuilder builder) {
        int n = bots.size();
        for (int i = 0; i < n; i++) {
            Player b = bots.get(i);
            int[] xz = base(i, n, radius);
            b.setGameMode(GameMode.SURVIVAL);
            b.setAllowFlight(true);
            b.setFlying(true);
            final int idx = i;
            withChunk(w, xz[0], xz[1], c -> {
                box(w, xz[0] - 1, SKY - 1, xz[1] - 1, 3, 3, Material.GLASS, 0);
                teleport(b, new Location(w, xz[0] + 0.5, SKY, xz[1] + 0.5));
                builder.build(idx, xz[0], xz[1]);
            });
        }
    }

    interface BaseBuilder {
        void build(int index, int bx, int bz);
    }

    /** Floor of w x d at y, glass walls of the given height, air inside. */
    private static void box(World w, int x0, int y, int z0, int wx, int dz, Material floor, int walls) {
        for (int x = x0 - 1; x <= x0 + wx; x++) {
            for (int z = z0 - 1; z <= z0 + dz; z++) {
                boolean edge = x < x0 || x >= x0 + wx || z < z0 || z >= z0 + dz;
                w.getBlockAt(x, y, z).setType(edge && walls == 0 ? Material.AIR : floor, false);
                for (int h = 1; h <= walls + 2; h++) {
                    Material m = edge && h <= walls ? Material.GLASS : Material.AIR;
                    w.getBlockAt(x, y + h, z).setType(m, false);
                }
            }
        }
    }

    private static <T extends Entity> void spawnMany(World w, int x0, int y, int z0, int size, int count, Class<T> type,
                                                     Random random) {
        for (int k = 0; k < count; k++) {
            Location loc = new Location(w, x0 + 0.5 + random.nextInt(size), y + 1, z0 + 0.5 + random.nextInt(size));
            w.spawn(loc, type, e -> {
                if (e instanceof LivingEntity le) {
                    le.setRemoveWhenFarAway(false);
                }
                e.setPersistent(true);
                if (e instanceof Ageable a) {
                    a.setAdult();
                }
            });
        }
    }

    // Mob pens at several distances from each player: a farm-heavy survival base.
    private void farm(World w, List<Player> bots, Map<String, String> p) {
        int scale = num(p, "scale", 100);
        night(w, false);
        skyBases(w, bots, num(p, "radius", 200), (i, bx, bz) -> {
            int y = SKY - 1;
            int animals = 50 * scale / 100;
            // Pen A, 12 blocks away: inside every activation range.
            box(w, bx + 8, y, bz - 4, 9, 9, Material.GLASS, 2);
            spawnMany(w, bx + 8, y, bz - 4, 9, animals / 2, Cow.class, random);
            spawnMany(w, bx + 8, y, bz - 4, 9, animals / 2, Sheep.class, random);
            // Pen B, about 28 blocks away: villagers with no beds or workstations.
            box(w, bx - 4, y, bz + 24, 9, 9, Material.GLASS, 2);
            spawnMany(w, bx - 4, y, bz + 24, 9, 25 * scale / 100, Villager.class, random);
            // Pen C, about 48 blocks away: monsters.
            box(w, bx - 52, y, bz - 4, 9, 9, Material.GLASS, 2);
            spawnMany(w, bx - 52, y, bz - 4, 9, animals / 2, Zombie.class, random);
            spawnMany(w, bx - 52, y, bz - 4, 9, animals / 2, Husk.class, random);
            // Pen D, about 72 blocks away: animals far from the player.
            box(w, bx - 5, y, bz - 77, 11, 11, Material.GLASS, 2);
            spawnMany(w, bx - 5, y, bz - 77, 11, animals * 6 / 10, Pig.class, random);
            spawnMany(w, bx - 5, y, bz - 77, 11, animals * 6 / 10, Chicken.class, random);
        });
    }

    private static final List<Class<? extends Entity>> TOWN_ANIMALS = List.of(Cow.class, Sheep.class, Pig.class, Chicken.class);

    // Players on the ground at night, each with animal pens spread around the base out to about 150 blocks:
    // a settled survival world where builds and farms sit at different distances from the players.
    private void town(World w, List<Player> bots, Map<String, String> p) {
        survival(w, bots, p);
        int radius = num(p, "radius", 200);
        int perPen = num(p, "animals", 10);
        int[] rings = {24, 56, 88, 120, 152};
        int n = bots.size();
        for (int i = 0; i < n; i++) {
            int[] xz = base(i, n, radius);
            for (int r = 0; r < rings.length; r++) {
                for (int d = 0; d < 4; d++) {
                    int px = xz[0] + (d == 0 ? rings[r] : d == 2 ? -rings[r] : 0) - 4;
                    int pz = xz[1] + (d == 1 ? rings[r] : d == 3 ? -rings[r] : 0) - 4;
                    Class<? extends Entity> type = TOWN_ANIMALS.get((r + d) % TOWN_ANIMALS.size());
                    withChunk(w, px, pz, c -> {
                        box(w, px, SKY - 1, pz, 9, 9, Material.GLASS, 2);
                        spawnMany(w, px, SKY - 1, pz, 9, perPen, type, random);
                    });
                }
            }
        }
    }

    private static final Material[] DROPS = {Material.COBBLESTONE, Material.DIRT, Material.STRING, Material.BONE,
            Material.ROTTEN_FLESH, Material.ARROW, Material.GUNPOWDER, Material.IRON_INGOT};

    // A mob farm output: a steady stream of items and experience orbs into a closed box.
    private void drops(World w, List<Player> bots, Map<String, String> p) {
        int items = num(p, "items", 2);
        int orbs = num(p, "orbs", 1);
        night(w, false);
        List<int[]> zones = new ArrayList<>();
        skyBases(w, bots, num(p, "radius", 200), (i, bx, bz) -> {
            box(w, bx + 16, SKY - 1, bz - 7, 15, 15, Material.GLASS, 4);
            zones.add(new int[]{bx + 16, bz - 7});
        });
        every(1L, () -> {
            for (int[] z : zones) {
                for (int k = 0; k < items; k++) {
                    Location loc = new Location(w, z[0] + 0.5 + random.nextInt(15), SKY + 3, z[1] + 0.5 + random.nextInt(15));
                    w.dropItem(loc, new ItemStack(DROPS[random.nextInt(DROPS.length)]));
                }
                for (int k = 0; k < orbs; k++) {
                    Location loc = new Location(w, z[0] + 0.5 + random.nextInt(15), SKY + 3, z[1] + 0.5 + random.nextInt(15));
                    int value = 1 + random.nextInt(7);
                    w.spawn(loc, ExperienceOrb.class, o -> o.setExperience(value));
                }
            }
        });
    }

    // Loops of four hoppers that pass items around forever, covered by stone.
    private void hoppers(World w, List<Player> bots, Map<String, String> p) {
        int loops = num(p, "loops", 100);
        boolean cover = !"false".equals(p.get("cover"));
        night(w, false);
        BlockFace[] faces = {BlockFace.EAST, BlockFace.SOUTH, BlockFace.WEST, BlockFace.NORTH};
        int[][] offs = {{0, 0}, {1, 0}, {1, 1}, {0, 1}};
        skyBases(w, bots, num(p, "radius", 200), (i, bx, bz) -> {
            int side = (int) Math.ceil(Math.sqrt(loops));
            int x0 = bx + 4;
            int z0 = bz - side * 3 / 2;
            box(w, x0, SKY - 1, z0, side * 3, side * 3, Material.GLASS, 0);
            for (int l = 0; l < loops; l++) {
                int lx = x0 + (l % side) * 3;
                int lz = z0 + (l / side) * 3;
                for (int k = 0; k < 4; k++) {
                    Block b = w.getBlockAt(lx + offs[k][0], SKY, lz + offs[k][1]);
                    BlockData data = Material.HOPPER.createBlockData();
                    ((Directional) data).setFacing(faces[k]);
                    b.setBlockData(data, false);
                    if (cover) {
                        w.getBlockAt(lx + offs[k][0], SKY + 1, lz + offs[k][1]).setType(Material.STONE, false);
                    }
                    if (b.getState() instanceof InventoryHolder h) {
                        if (k == 0) {
                            h.getInventory().addItem(new ItemStack(Material.COBBLESTONE, 64));
                        } else if (k == 2) {
                            h.getInventory().addItem(new ItemStack(Material.DIRT, 32));
                        }
                    }
                }
            }
        });
    }

    // Grids of redstone dust that are switched on and off by a power block.
    private void redstone(World w, List<Player> bots, Map<String, String> p) {
        int grids = num(p, "grids", 8);
        int size = num(p, "size", 16);
        int period = num(p, "period", 4);
        night(w, false);
        List<int[]> sources = new ArrayList<>();
        skyBases(w, bots, num(p, "radius", 200), (i, bx, bz) -> {
            for (int g = 0; g < grids; g++) {
                int gx = bx + 4 + (g % 4) * (size + 3);
                int gz = bz - 2 * (size + 3) + (g / 4) * (size + 3);
                box(w, gx, SKY - 1, gz, size, size, Material.STONE, 0);
                for (int x = 0; x < size; x++) {
                    for (int z = 0; z < size; z++) {
                        w.getBlockAt(gx + x, SKY, gz + z).setType(Material.REDSTONE_WIRE, false);
                    }
                }
                w.getBlockAt(gx - 1, SKY - 1, gz).setType(Material.STONE, false);
                sources.add(new int[]{gx - 1, gz, sources.size()});
            }
        });
        every(1L, () -> {
            tick++;
            for (int[] s : sources) {
                if ((tick + s[2]) % period == 0) {
                    Block b = w.getBlockAt(s[0], SKY, s[1]);
                    b.setType(b.getType() == Material.REDSTONE_BLOCK ? Material.AIR : Material.REDSTONE_BLOCK, true);
                }
            }
        });
    }

    // Clusters of primed TNT on real terrain near each player, one spot after another.
    private void tnt(World w, List<Player> bots, Map<String, String> p) {
        int count = num(p, "count", 16);
        int period = num(p, "period", 60);
        survival(w, bots, p);
        BenchProbe.gameRule(w, false, "doMobSpawning", "spawn_mobs");
        int n = bots.size();
        int radius = num(p, "radius", 200);
        List<int[]> spots = new ArrayList<>();
        for (int i = 0; i < n; i++) {
            int[] xz = base(i, n, radius);
            for (int s = 0; s < 8; s++) {
                double a = 2 * Math.PI * s / 8;
                spots.add(new int[]{xz[0] + (int) Math.round(Math.cos(a) * 32), xz[1] + (int) Math.round(Math.sin(a) * 32)});
            }
        }
        final int[] next = {0};
        every(period, () -> {
            if (tick++ < 2) {
                return; // give the players time to land
            }
            for (int i = 0; i < n; i++) {
                int[] s = spots.get((next[0] % 8) + i * 8);
                int gy = w.getHighestBlockYAt(s[0], s[1]);
                for (int k = 0; k < count; k++) {
                    Location loc = new Location(w, s[0] + 0.5 + random.nextDouble() * 3 - 1.5, gy + 1,
                            s[1] + 0.5 + random.nextDouble() * 3 - 1.5);
                    int fuse = 30 + random.nextInt(20);
                    w.spawn(loc, TNTPrimed.class, t -> t.setFuseTicks(fuse));
                }
            }
            next[0]++;
        });
    }
}
