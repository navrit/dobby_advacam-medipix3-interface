from multiprocessing.connection import Client

address = ('localhost', 6000)
stop = False
with Client(address, authkey=b'go fuck yourself') as conn:
    while not stop:
        msg = conn.recv()
        print(msg)           # => [2.25, None, 'junk', float]
        if msg == "END":
            stop = True
    # print(conn.recv_bytes())     # => 'hello'
    conn.send("Sent from client")
