"""Plot the log from log_downbeat.py: angle, length and fist state over time."""
import csv

import matplotlib.pyplot as plt

rows = list(csv.DictReader(open("downbeat_log.csv")))
t = [float(r["t_capture_ms"]) / 1000 for r in rows]

fig, ax = plt.subplots(3, 1, sharex=True, figsize=(11, 7))
ax[0].plot(t, [float(r["angle_deg"]) for r in rows])
ax[0].set_ylabel("angle (deg)")
ax[1].plot(t, [float(r["length"]) for r in rows])
ax[1].set_ylabel("length")
ax[2].step(t, [int(r["fist"]) for r in rows], where="post")
ax[2].set_ylabel("fist")
ax[2].set_xlabel("time (s)")
fig.suptitle("Wrist downbeat: slow flicks, fast flicks, then normal movement")
plt.tight_layout()
plt.show()
