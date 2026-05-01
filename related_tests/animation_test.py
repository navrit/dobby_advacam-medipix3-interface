""" Related to AdvacamMedipix3Interface preview, something very similar
 but much more generic will be used for the other detector interfaces. """

import random
import time
import numpy as np
import matplotlib.pyplot as plt
from matplotlib.animation import FuncAnimation

# Initiate figure and ax objects
fig, ax = plt.subplots()
img = np.ones((100, 100))
im_obj = ax.imshow(img, vmin=0, vmax=1)


def init():
    """
    This init function defines the initial plot parameter
    """
    # Set initial parameter for the plot
    # ax.set_xlim(0, 100)
    # ax.set_ylim(0, 100)
    return im_obj,


def animate(frame):
    """
    This function will be called periodically by FuncAnimation. Frame parameter will be passed on each call as a counter.
    """
    img[(random.randint(0, 99), random.randint(0, 99))] = 0
    im_obj.set_data(img)
    time.sleep(.5)
    # , because it needs a SEQUENCE OF ARTISTS
    return im_obj,


# Create FuncAnimation object and plt.show() to show the updated animation
ani = FuncAnimation(fig, animate,
                    interval=0, init_func=init, blit=True)
plt.show()
