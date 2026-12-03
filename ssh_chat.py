
import threading
import paramiko

from storage import save_message


def receive_messages(channel, stop_event, peer_name):
    """Receive encrypted messages through the SSH channel."""

    buffer = ""

    try:
        while not stop_event.is_set():
            if channel.recv_ready():
                data = channel.recv(4096)

                if not data:
                    print("\nPeer disconnected.")
                    stop_event.set()
                    break

                buffer += data.decode("utf-8")

                while "\n" in buffer:
                    message, buffer = buffer.split("\n", 1)

                    if message == "/quit":
                        print("\nPeer ended the conversation.")
                        stop_event.set()
                        return

                    if message:
                        save_message("received", peer_name, message)
                        print(f"\nPeer: {message}")
                        print("You: ", end="", flush=True)

            elif channel.closed:
                print("\nSSH channel closed.")
                stop_event.set()
                break

            else:
                stop_event.wait(0.1)

    except (OSError, UnicodeError, paramiko.SSHException) as error:
        if not stop_event.is_set():
            print(f"\nConnection interrupted: {error}")
            stop_event.set()


def start_chat(channel, peer_name):
    """Run a bidirectional encrypted chat session."""

    stop_event = threading.Event()

    print("\nSSH encrypted connection established!")
    print("Type /quit to leave the conversation.\n")

    receiver = threading.Thread(
        target=receive_messages,
        args=(channel, stop_event, peer_name),
        daemon=True
    )

    receiver.start()

    try:
        while not stop_event.is_set():
            try:
                message = input("You: ")
            except EOFError:
                break

            if stop_event.is_set():
                break

            if not message.strip():
                continue

            try:
                channel.sendall((message + "\n").encode("utf-8"))

                if message != "/quit":
                    save_message("sent", peer_name, message)

            except (OSError, paramiko.SSHException) as error:
                print(f"\nCould not send message: {error}")
                break

            if message == "/quit":
                break

    except KeyboardInterrupt:
        print("\nClosing encrypted chat...")

    finally:
        stop_event.set()

        try:
            channel.close()
        except OSError:
            pass

        print("Encrypted chat closed.")
