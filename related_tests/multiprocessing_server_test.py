import sys
from multiprocessing.connection import Listener


def start_server():
    address = ('localhost', 6000)     # family is deduced to be 'AF_INET'
    while True:
        with Listener(address, authkey=b'go fuck yourself') as listener:
            with listener.accept() as conn:
                print('connection accepted from', listener.last_accepted)
                # conn.send([2.25, None, 'junk', float])
                # conn.send_bytes(b'hello')

                test_msg = [0, "start_acquisition", True]
                for i in range(4):
                    test_msg[0] = i
                    conn.send(test_msg)
                conn.send("Sent from server")
                conn.send("END")
                response = conn.recv()
                print(response)


if __name__ == '__main__':
    try:
        start_server()
    except KeyboardInterrupt:
        print('Interrupted')
        sys.exit(0)
