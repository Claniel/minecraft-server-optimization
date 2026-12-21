package io.github.claniel.benchprobe;

import com.destroystokyo.paper.event.server.ServerTickEndEvent;
import org.bukkit.event.EventHandler;
import org.bukkit.event.EventPriority;
import org.bukkit.event.Listener;

/** Paper only: the exact duration of every tick, in milliseconds. */
final class PaperTicks implements Listener {
    private final Recorder recorder;

    PaperTicks(Recorder recorder) {
        this.recorder = recorder;
    }

    @EventHandler(priority = EventPriority.MONITOR)
    public void onTickEnd(ServerTickEndEvent event) {
        recorder.onTickEnd(event.getTickDuration());
    }
}
