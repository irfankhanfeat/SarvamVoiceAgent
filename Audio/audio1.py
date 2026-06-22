import sounddevice as sd

fs = 44100
duration = 5.0 #second

myRec = sd.rec(int(duration*fs), samplerate=fs, channels=1)

sd.wait()

sd.play(myRec, fs)