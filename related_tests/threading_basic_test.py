import logging
import threading
import time


def thread_function(name, a):
    logging.info("Thread %s - %s: starting", name, a)
    time.sleep(2)
    logging.info("Thread %s: finishing", name)


if __name__ == "__main__":
    """
    1. It is possible to make a thread and NOT start it, no error will appear.
    2. You cannot join a thread which has not been started.
    """
    format = "%(asctime)s: %(message)s"
    logging.basicConfig(format=format, level=logging.INFO,
                        datefmt="%H:%M:%S")

    logging.info("Main    : before creating thread")
    x = threading.Thread(target=thread_function, args=(1, 1))
    y = threading.Thread(target=thread_function, args=(5, 5))
    z = threading.Thread(target=thread_function, args=(7, 7))
    logging.info("Main    : before running thread")
    x.start()
    y.start()
    z.start()
    logging.info("Main    : wait for the thread to finish")
    # x.join()
    logging.info("Main    : all done")
