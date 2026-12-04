"""Quick mic diagnostic -- tests each input device for 3 seconds and shows RMS."""
import sounddevice as sd
import numpy as np
import time

print("\n=== MICROPHONE DIAGNOSTIC ===\n")
print("Speak into your microphone during the test!\n")

devices = sd.query_devices()
input_devices = [(i, d) for i, d in enumerate(devices) if d['max_input_channels'] > 0]

for idx, dev in input_devices:
    name = dev['name']
    print(f"\n--- Testing Device [{idx}]: {name} ---")
    try:
        duration = 2.0
        audio = sd.rec(
            int(16000 * duration),
            samplerate=16000,
            channels=1,
            dtype='int16',
            device=idx,
        )
        print(f"    Recording for {duration}s... SPEAK NOW!")
        sd.wait()
        
        samples = audio.flatten().astype(np.float64)
        rms = np.sqrt(np.mean(samples ** 2))
        peak = np.max(np.abs(samples))
        
        if rms > 500:
            status = "[OK] VOICE DETECTED!"
        elif rms > 100:
            status = "[??] Low signal"
        else:
            status = "[XX] Silent/muted"
        
        print(f"    RMS={rms:.0f}  Peak={peak:.0f}  {status}")
        
    except Exception as e:
        print(f"    [ERR] Error: {e}")

print("\n\n=== RESULT ===")
print("Use the device number that shows '[OK] VOICE DETECTED!'")
print("Then tell me that number and I'll configure Nova to use it.\n")
