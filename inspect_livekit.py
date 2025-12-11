import livekit.plugins.turn_detector
import inspect

with open("inspection_result.txt", "w") as f:
    f.write(f"Dir: {dir(livekit.plugins.turn_detector)}\n")
    for name, obj in inspect.getmembers(livekit.plugins.turn_detector):
        f.write(f"{name}: {obj}\n")
