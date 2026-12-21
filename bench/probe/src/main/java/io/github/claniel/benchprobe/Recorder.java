package io.github.claniel.benchprobe;

import com.sun.management.GarbageCollectionNotificationInfo;
import org.bukkit.Bukkit;
import org.bukkit.World;
import org.bukkit.entity.Entity;
import org.bukkit.entity.ExperienceOrb;
import org.bukkit.entity.Item;
import org.bukkit.entity.LivingEntity;
import org.bukkit.entity.Player;

import javax.management.NotificationEmitter;
import javax.management.openmbean.CompositeData;
import java.io.File;
import java.io.IOException;
import java.lang.management.GarbageCollectorMXBean;
import java.lang.management.ManagementFactory;
import java.lang.management.MemoryMXBean;
import java.lang.management.ThreadMXBean;
import java.nio.charset.StandardCharsets;
import java.nio.file.Files;
import java.util.ArrayList;
import java.util.LinkedHashMap;
import java.util.List;
import java.util.Locale;
import java.util.Map;

/** Collects tick times, per second samples and GC events between "measure start" and "measure stop". */
final class Recorder {
    private final BenchProbe plugin;
    private final MemoryMXBean memory = ManagementFactory.getMemoryMXBean();
    private final ThreadMXBean threads = ManagementFactory.getThreadMXBean();

    private volatile boolean recording;
    private double[] ticks = new double[4096];
    private int tickCount;
    private long schedulerTicks;
    private long startNanos;
    private long startMainCpu;
    private long startProcessCpu;
    private long startNewChunks;
    private final List<String> samples = new ArrayList<>();
    private final List<String> gcEvents = new ArrayList<>();
    private final Map<String, long[]> gcStart = new LinkedHashMap<>();

    Recorder(BenchProbe plugin) {
        this.plugin = plugin;
        for (GarbageCollectorMXBean gc : ManagementFactory.getGarbageCollectorMXBeans()) {
            if (gc instanceof NotificationEmitter emitter) {
                emitter.addNotificationListener((n, handback) -> {
                    if (!recording || !GarbageCollectionNotificationInfo.GARBAGE_COLLECTION_NOTIFICATION.equals(n.getType())) {
                        return;
                    }
                    GarbageCollectionNotificationInfo info = GarbageCollectionNotificationInfo.from((CompositeData) n.getUserData());
                    synchronized (gcEvents) {
                        gcEvents.add("{\"name\":" + q(info.getGcName()) + ",\"action\":" + q(info.getGcAction())
                                + ",\"cause\":" + q(info.getGcCause()) + ",\"ms\":" + info.getGcInfo().getDuration() + "}");
                    }
                }, null, null);
            }
        }
    }

    void start() {
        synchronized (this) {
            ticks = new double[4096];
            tickCount = 0;
        }
        schedulerTicks = 0;
        samples.clear();
        synchronized (gcEvents) {
            gcEvents.clear();
        }
        gcStart.clear();
        for (GarbageCollectorMXBean gc : ManagementFactory.getGarbageCollectorMXBeans()) {
            gcStart.put(gc.getName(), new long[]{gc.getCollectionCount(), gc.getCollectionTime()});
        }
        startMainCpu = mainCpu();
        startProcessCpu = processCpu();
        startNewChunks = plugin.newChunks;
        startNanos = System.nanoTime();
        recording = true;
    }

    synchronized void onTickEnd(double ms) {
        if (!recording) {
            return;
        }
        if (tickCount == ticks.length) {
            double[] bigger = new double[ticks.length * 2];
            System.arraycopy(ticks, 0, bigger, 0, ticks.length);
            ticks = bigger;
        }
        ticks[tickCount++] = ms;
    }

    void onSchedulerTick() {
        if (recording) {
            schedulerTicks++;
        }
    }

    void sample() {
        if (!recording) {
            return;
        }
        int entities = 0;
        int chunks = 0;
        int items = 0;
        int orbs = 0;
        int mobs = 0;
        for (World w : Bukkit.getWorlds()) {
            chunks += w.getLoadedChunks().length;
            for (Entity e : w.getEntities()) {
                entities++;
                if (e instanceof Item) {
                    items++;
                } else if (e instanceof ExperienceOrb) {
                    orbs++;
                } else if (e instanceof LivingEntity && !(e instanceof Player)) {
                    mobs++;
                }
            }
        }
        double t = (System.nanoTime() - startNanos) / 1e9;
        samples.add(String.format(Locale.ROOT,
                "{\"t\":%.2f,\"ticks\":%d,\"entities\":%d,\"mobs\":%d,\"items\":%d,\"orbs\":%d,\"chunks\":%d,"
                        + "\"players\":%d,\"heap_used_mb\":%.1f,\"main_cpu_ms\":%.1f,\"new_chunks\":%d}",
                t, schedulerTicks, entities, mobs, items, orbs, chunks, Bukkit.getOnlinePlayers().size(),
                memory.getHeapMemoryUsage().getUsed() / 1048576.0, (mainCpu() - startMainCpu) / 1e6,
                plugin.newChunks - startNewChunks));
    }

    void stopAndSave(String name) {
        sample();
        recording = false;
        double elapsed = (System.nanoTime() - startNanos) / 1e9;
        StringBuilder sb = new StringBuilder(1 << 16);
        sb.append("{\n\"elapsed_s\":").append(fmt(elapsed));
        sb.append(",\n\"scheduler_ticks\":").append(schedulerTicks);
        sb.append(",\n\"tps\":").append(fmt(schedulerTicks / Math.max(elapsed, 0.001)));
        sb.append(",\n\"main_thread_cpu_ms\":").append(fmt((mainCpu() - startMainCpu) / 1e6));
        sb.append(",\n\"process_cpu_ms\":").append(fmt((processCpu() - startProcessCpu) / 1e6));
        sb.append(",\n\"new_chunks\":").append(plugin.newChunks - startNewChunks);
        // Committed memory: what the JVM has really claimed for the heap and for class data, code and so on.
        sb.append(",\n\"heap_committed_mb\":").append(fmt(memory.getHeapMemoryUsage().getCommitted() / 1048576.0));
        sb.append(",\n\"nonheap_committed_mb\":").append(fmt(memory.getNonHeapMemoryUsage().getCommitted() / 1048576.0));
        sb.append(",\n\"server\":{\"name\":").append(q(Bukkit.getName()))
                .append(",\"version\":").append(q(Bukkit.getVersion()))
                .append(",\"minecraft\":").append(q(Bukkit.getBukkitVersion()))
                .append(",\"java\":").append(q(System.getProperty("java.version")))
                .append(",\"java_vendor\":").append(q(System.getProperty("java.vendor")))
                .append(",\"paper_tick_event\":").append(plugin.paper).append('}');
        sb.append(",\n\"jvm_flags\":[");
        boolean first = true;
        for (String arg : ManagementFactory.getRuntimeMXBean().getInputArguments()) {
            // Only memory and GC flags; anything else could carry paths.
            if (arg.startsWith("-X") && !arg.contains("/") && !arg.contains("\\")) {
                sb.append(first ? "" : ",").append(q(arg));
                first = false;
            }
        }
        sb.append("]");
        sb.append(",\n\"gc_totals\":{");
        first = true;
        for (GarbageCollectorMXBean gc : ManagementFactory.getGarbageCollectorMXBeans()) {
            long[] s = gcStart.getOrDefault(gc.getName(), new long[]{0, 0});
            sb.append(first ? "" : ",").append(q(gc.getName())).append(":{\"count\":")
                    .append(gc.getCollectionCount() - s[0]).append(",\"ms\":").append(gc.getCollectionTime() - s[1]).append('}');
            first = false;
        }
        sb.append("}");
        sb.append(",\n\"gc_events\":[");
        synchronized (gcEvents) {
            sb.append(String.join(",", gcEvents));
        }
        sb.append("]");
        sb.append(",\n\"samples\":[\n").append(String.join(",\n", samples)).append("\n]");
        sb.append(",\n\"tick_ms\":[");
        synchronized (this) {
            for (int i = 0; i < tickCount; i++) {
                if (i > 0) {
                    sb.append(',');
                }
                sb.append(String.format(Locale.ROOT, "%.3f", ticks[i]));
            }
        }
        sb.append("]\n}\n");
        File dir = plugin.getDataFolder();
        dir.mkdirs();
        String safe = name.replaceAll("[^A-Za-z0-9._-]", "_");
        try {
            Files.writeString(new File(dir, safe).toPath(), sb.toString(), StandardCharsets.UTF_8);
            plugin.getLogger().info("BENCH-SAVED " + safe + " ticks=" + tickCount + " tps=" + fmt(schedulerTicks / Math.max(elapsed, 0.001)));
        } catch (IOException e) {
            plugin.getLogger().severe("BENCH-ERROR could not save: " + e.getMessage());
        }
    }

    private long mainCpu() {
        try {
            long v = threads.getThreadCpuTime(plugin.mainThreadId);
            return Math.max(v, 0);
        } catch (UnsupportedOperationException e) {
            return 0;
        }
    }

    private static long processCpu() {
        if (ManagementFactory.getOperatingSystemMXBean() instanceof com.sun.management.OperatingSystemMXBean os) {
            return os.getProcessCpuTime();
        }
        return 0;
    }

    private static String fmt(double d) {
        return String.format(Locale.ROOT, "%.3f", d);
    }

    static String q(String s) {
        if (s == null) {
            return "null";
        }
        StringBuilder sb = new StringBuilder("\"");
        for (char c : s.toCharArray()) {
            switch (c) {
                case '"' -> sb.append("\\\"");
                case '\\' -> sb.append("\\\\");
                case '\n' -> sb.append("\\n");
                default -> {
                    if (c < 0x20) {
                        sb.append(String.format("\\u%04x", (int) c));
                    } else {
                        sb.append(c);
                    }
                }
            }
        }
        return sb.append('"').toString();
    }
}
