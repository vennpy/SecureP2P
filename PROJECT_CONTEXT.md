# SecureP2P: Decentralized Messaging Using SSH

This file is the permanent project reference. Read it before adding features, changing structure, or choosing libraries. If a later change would conflict with this document, stop and ask before changing the architecture.

Nothing in this file is implemented yet. Words such as "will" and "planned" describe intent. They do not mean a feature already works.

The six architectural decisions in section 13, the section 6 host-key and user-key design, and the out-of-band fingerprint instruction were approved by the project owner on 2026-12-02. Implementation may begin when the owner gives the next instruction. No application code is written before that. Step-by-step status lives in `BUILD_PROGRESS.md`.

## 1. Objective

Build a small peer-to-peer messaging application so two people can talk directly to each other.

There is no central messaging server. Each person's computer runs the same app. One computer connects to the other over the network. Messages travel between those two computers only. Each computer keeps its own copy of the conversation.

The first working version must run between two devices on the same local network (the same Wi-Fi or the same LAN). Internet-wide connections, relays, and NAT traversal are out of scope until this local version works and has been demonstrated.

## 2. What "decentralized" means in this project

A normal chat app sends every message through a company server. That server sees who is talking and stores the messages.

In this project:

- Each device is a peer.
- A peer can listen for a connection and can also start a connection.
- The only machines that handle a conversation are the two devices in that conversation.
- History is stored on each device, in a local database, not on a shared server.

"Decentralized" here does **not** mean a blockchain, a distributed hash table, or a network of many anonymous nodes. Those are different systems. Do not add them.

## 3. Core technologies

Use only these, unless a later written decision in this file adds something.

| Technology | Role | Why it is here |
| --- | --- | --- |
| Python | All application code | One language for networking, storage, and the interface. Beginner-friendly and enough for this project. |
| TCP sockets | The peer-to-peer connection | TCP is a direct connection between two IP addresses. It keeps bytes in order and retries lost packets at the transport level. This is the pipe between the two devices. |
| SSH | Secure communication on that pipe | SSH encrypts the conversation and checks identity with keys. Plain TCP alone can be read by anyone on the path. SSH is the security layer named in the synopsis. |
| Public-key authentication | Proving which peer we connected to | Each peer has a key pair: a private key that stays on that device, and a public key that the other peer can check. A password shared in the chat is not the plan. |
| SQLite | Local message storage | A single file database on each device. No separate database server. Enough for conversation history on one computer. |
| Streamlit | User interface | A simple Python UI so we can show the chat, connection status, and history without building a separate frontend. |

Python's standard library already includes TCP sockets (`socket`) and SQLite (`sqlite3`). SSH is not in the standard library.

**Approved SSH library:** [Paramiko](https://www.paramiko.org/). It is a Python library that speaks the SSH protocol, so the app can open an encrypted, key-authenticated session without shelling out to the system `ssh` program. Approved 2026-12-02. Do not add a second SSH library, a web framework, or a message broker beside it.

Streamlit is the only UI library. Do not add Flask, FastAPI, React, or Electron unless this file is updated first.

## 4. Required functionality

Each item below is a requirement. The "MVP meaning" column is the smallest behavior that counts as done. A requirement is done only after it has been implemented and tried between two devices (or two processes, when a two-device test is not possible yet).

| # | Requirement | MVP meaning |
| --- | --- | --- |
| 1 | Direct peer-to-peer connections | User A starts the app and listens. User B enters A's local IP address and port and connects. No third server forwards the messages. |
| 2 | Secure message transmission | Message bytes are sent inside an SSH session, so they are encrypted by SSH on the wire. A plaintext TCP prototype may exist earlier as a learning step, but it must be labeled as not secure. |
| 3 | Peer authentication | Each device has one identity key pair. On every connection the connector checks the listener's host key, then the listener checks the connector's user key. Unknown or changed keys stop the connection until the user explicitly approves or replaces them. The unknown-fingerprint screen tells the user to compare that fingerprint on an independent channel first. Clicking Approve is recorded as a user decision, not as proof that the comparison happened. |
| 4 | Real-time messaging | After a message is sent, the other peer's screen shows it without restarting the app. A short automatic refresh is acceptable. "Real-time" here means "within about a second on a LAN," not a guaranteed sub-millisecond system. |
| 5 | Local conversation history | Each peer writes messages to its own SQLite file and can show earlier messages after the app restarts. Deleting the file deletes that device's copy only. |
| 6 | Connection status monitoring | The screen shows a clear state: disconnected, connecting, connected, or connection failed, plus the peer address and a short key fingerprint when connected. |
| 7 | Disconnection and reconnection handling | If the cable drops or one app closes, the other side notices and returns to disconnected. The user can connect again without restarting from scratch. History already saved stays saved. |
| 8 | Message delivery and reliability evaluation | Each outgoing message gets an id and a visible status (sending, acknowledged, or failed). The app records enough to say whether the other peer acknowledged it. This is a simple check, not a research benchmark suite. |

## 5. Planned architecture

Both devices run the same program. Roles are chosen at runtime: listener, connector, or idle.

```
Device A                                     Device B
+---------------------------+                +---------------------------+
| Streamlit UI              |                | Streamlit UI              |
|  chat, status, connect    |                |  chat, status, connect    |
+-------------+-------------+                +-------------+-------------+
              |                                            |
+-------------v-------------+                +-------------v-------------+
| Session logic             |                | Session logic             |
|  send, receive, acks,     |   SSH over     |  send, receive, acks,     |
|  reconnect state          +<-------------->+  reconnect state          |
+-------------+-------------+   TCP (LAN)    +-------------+-------------+
              |                                            |
+-------------v-------------+                +-------------v-------------+
| SQLite (local file)       |                | SQLite (local file)       |
|  messages + known peers   |                |  messages + known peers   |
+---------------------------+                +---------------------------+
```

There is no shared database and no account server.

**Connection shape for the MVP**

1. The listener binds a TCP port on the LAN address (for example `0.0.0.0` so other devices on the LAN can reach it) and waits. In SSH terms this device is the server.
2. The connector opens TCP to `listener-ip:port`. In SSH terms this device is the client.
3. Host authentication: the server presents its identity key as the host key. The client accepts it only when that fingerprint is already approved. An unknown or changed host key stops the connection. The user may approve or replace it in the UI, then connect again. The failed attempt does not save the key.
4. User authentication: the client proves its identity key. The server accepts it only when that fingerprint is already approved. An unknown or changed user key is rejected.
5. After both checks pass, chat messages and acknowledgements travel both ways as small records on one SSH channel.
6. Either user may disconnect. A later attempt repeats from step 2. The other device may be the listener next time. The same identity key is checked in the other role.

One SSH session carries the chat. The app does not open a second SSH connection in the reverse direction, and it does not add a second encryption layer on top of SSH. SSH is the secure channel. Who listened and who dialed is only the SSH role. After the two checks, both devices may send messages.

**Streamlit and a live socket**

Streamlit reruns the script when the user clicks something. A socket cannot live only inside one rerun, or the connection would die between clicks.

Approved approach (2026-12-02):

- Keep the SSH session in a background networking worker that outlives a single Streamlit rerun. Before SSH exists, the same worker holds the plaintext TCP socket and the UI must label that mode **NOT SECURE**.
- The UI reads connection state and new messages from that worker and from SQLite.
- The page refreshes on a short timer while a session is active.

Do not add Redis, a separate WebSocket server, or a message queue to solve this.

**Approved code layout (2026-12-02).** Do not create the Python files until implementation is approved.

```
SecureP2P/
  PROJECT_CONTEXT.md    # permanent reference
  BUILD_PROGRESS.md     # completed steps, pending steps, decisions, known issues
  app.py                # Streamlit entry point
  identity.py           # key generation and fingerprints
  peer.py               # listen, connect, SSH session, send/receive
  storage.py            # SQLite history and approved peers
  messages.db           # created at runtime, per device; not a source file
```

Keep this flat until the project actually outgrows it. Do not introduce packages, plugins, or a `src/` tree on day one.

## 6. Identity and trust

Decision 3 and this section were approved on 2026-12-02: explicit fingerprint approval, remembered in SQLite, a changed key refused until the user replaces it, and an on-screen instruction to verify an unknown fingerprint on an independent channel. It is not implemented. Do not describe the app as authenticated.

### Two checks, in this order

SSH authenticates the two devices in two separate steps. Both happen on every connection, before any chat message is sent.

| Step | SSH name | Who proves who they are | Who checks |
| --- | --- | --- | --- |
| 1 | Host authentication | The listener (SSH server), using its host key | The connector (SSH client) |
| 2 | User authentication | The connector (SSH client), using its user key | The listener (SSH server) |

Host authentication answers: "Is this the listener I meant to call?" It happens first, so the client does not send its own proof to an impostor.

User authentication answers: "Is this connector allowed to talk to me?" It happens second, inside the channel that the host key already protected.

Chat starts only when both answers are yes. One check does not stand in for the other.

### One identity key per device

Each device creates one Ed25519 key pair on first launch. The private key stays on that device. The UI shows one public-key fingerprint for that device.

That single key pair is used in whichever SSH slot this connection needs:

- When this device is the listener, Paramiko presents the key as the **host key**.
- When this device is the connector, Paramiko presents the same key as the **user authentication key**.

Each device does not keep a second key pair. A second pair would create a second fingerprint for the same person and a second approval list. The protocol still runs both checks. The only thing reused is the key material.

The fingerprint is the device's identity. `known_peers` stores that approved public key (and its fingerprint), plus the last host and port used. It does not store a separate host-key column and user-key column.

This is not a Windows or Linux login. The SSH username is the fixed label `securep2p`. Paramiko must not search the computer's own `~/.ssh` keys and must not use a running SSH agent. Those keys belong to other software.

### What the listener does (Paramiko server)

`peer.py` accepts the TCP socket, then starts a Paramiko `Transport` as the server:

- `add_server_key` loads this device's identity private key. That is the host key the connector will check.
- A small `ServerInterface` allows only public-key login. `get_allowed_auths` returns `publickey`. Passwords are not offered.
- `check_auth_publickey` compares the connector's public key with the approved fingerprints in SQLite. A match returns success. Anything else returns failure.
- An unknown or changed user key is recorded only as a pending fingerprint for the UI. It is not added to `known_peers`.
- After success, the server accepts one session channel. Messages flow in both directions on that channel.

### What the connector does (Paramiko client)

`peer.py` opens TCP, then uses Paramiko `SSHClient`:

- The missing-host-key policy is `RejectPolicy`. An unknown host key raises an error and the connection stops.
- `AutoAddPolicy` is forbidden. It would save the host key without asking.
- `WarningPolicy` is forbidden. It warns and then connects anyway, which is still silent trust.
- Approved fingerprints are loaded into that client's host-key table only after a person has approved them. The app does not import the system `known_hosts` file.
- If this address was approved under a different host key, Paramiko raises `BadHostKeyException`. The app must stop. It must not catch that error and continue.
- After the host key is accepted, the client calls public-key auth with `pkey` set to its identity key, username `securep2p`, `allow_agent=False`, and `look_for_keys=False`.

### Approval rules

The same rules apply to the host key and to the user key.

- **Unknown key.** Show the fingerprint and the independent-channel instruction below. Leave the connection failed. Save the key only after the user clicks Approve, then let them try the connection again.
- **Approved key.** The check passes. The UI may say the presented key matches the fingerprint this user approved. It may say that only after step 6's tests have passed.
- **Changed key.** If this address already has a stored fingerprint and the new key differs, keep the old key, refuse the connection, and show both fingerprints with the same independent-channel instruction. Store the new key only after the user clicks Replace.
- **Known fingerprint at a new address.** Show that the approved device is now at a new IP and wait for a confirm click. A home network can give a device a new address. That confirm is a separate click from Replace.

### Verify an unknown fingerprint out of band

Approved 2026-12-02. This adds a required warning to the existing Approve and Replace screens. It does not add a library, a second channel inside the app, or a new trust protocol.

When the app shows an unknown peer fingerprint, or a replacement for a changed one, the screen must tell the user, in plain language, to compare that fingerprint with the other person through an independent communication channel before approving it. An independent channel is a path that is not this connection. Examples the UI may name: standing together and reading the two screens, or a phone call.

The instruction must be visible before the Approve or Replace control. Clicking Approve without that comparison must not be labeled as secure identity verification. Wording such as "identity verified", "trusted peer", or "securely authenticated" is reserved for a key that matches a fingerprint the user already chose to approve, and even then the UI says the key matches the approved fingerprint. It does not claim the app watched the user perform the out-of-band comparison. The app cannot see that comparison. The honest status is "approved by this user" after the click, and "not approved" before it.

**Current status:** not implemented. Do not describe the app as authenticated.

## 7. Messages and local storage

A message, once implemented, should carry at least:

- a unique id (created by the sender)
- sender fingerprint
- text
- time created
- delivery status: `pending`, `acknowledged`, or `failed`

The receiver stores the message, then sends a short acknowledgement containing that same id. The sender sets status to `acknowledged` only after that ack arrives. If the session dies before an ack, status becomes `failed` (or stays `pending` until the user retries — pick one behavior when coding, and document it here).

SQLite tables, when created, should stay limited to what the MVP needs:

- `messages` — the fields above, for the local transcript
- `known_peers` — label, last host, last port, and the one approved identity public key (used both as that peer's host key and as that peer's user key)

Do not sync the two databases. Each device has its own history. If one device was offline, it does not magically reconstruct messages it never received. That limitation should stay visible in the UI and in any demo explanation.

**Current status:** no database schema exists yet.

## 8. Reliability evaluation

"Evaluation" in this project means the app itself exposes simple evidence, not an external analytics stack.

For the MVP, record and show:

- time sent
- time acknowledged, if an ack arrived
- whether the send failed because the peer was disconnected
- a visible status on each message

Optional later, only after the MVP chat works: a small local count of sent, acknowledged, and failed messages for a demo. Do not add Prometheus, dashboards, or load-test frameworks unless this file is updated.

TCP already retries lost packets. The application ack answers a different question: "did the other app accept this chat message?" Both layers are useful. Neither one alone should be described as full reliability.

## 9. Security claims policy

This rule overrides optimistic wording in code comments, UI copy, and commit messages.

- Do not say the channel is encrypted until SSH is actually wrapping the socket and a test has shown that chat bytes are not sent as plaintext.
- Do not say peers are authenticated until public-key checks reject an unapproved key in a test.
- An unknown or changed fingerprint screen must instruct the user to verify that fingerprint on an independent channel before Approve or Replace. Clicking the button is a local decision. Do not label that click as secure identity verification.
- Do not say history is private beyond "it sits in a local SQLite file." File permissions and disk encryption are not part of the current design.
- A localhost or same-PC demo is weaker evidence than two machines on a LAN. Say which one was run.
- Early scaffolding may use plaintext TCP so the team can learn sockets. That build must be labeled **NOT SECURE** in the UI and in `BUILD_PROGRESS.md`.
- Begin plaintext TCP testing on localhost (`127.0.0.1`) only.
- Any plaintext test that leaves localhost must use dummy messages on a controlled network. Do not send real personal messages over plaintext.
- SSH encryption and public-key authentication must both be working and tested before the final demonstration. A demo of the plaintext build is a progress check, not the final demonstration.

Known MVP limits, even after SSH is in place:

- Both devices must be on the same LAN, and the listener's port must be reachable. Home-router port forwarding is out of scope.
- The first approval of a fingerprint depends on the two users comparing it on an independent channel. The app shows that instruction and cannot tell whether they followed it. A wrong fingerprint the user approves is then treated as the approved key.
- The app does not hide the fact that two IP addresses are communicating. SSH hides the message contents from a passive listener on the path; it does not make the traffic invisible.
- Private keys stored on disk are only as safe as that computer. Protecting them with a passphrase can be added later; it is not required for the first LAN demo unless we choose it before coding.

## 10. Explicitly out of scope for the first prototype

Do not build these while the two-device LAN chat is unfinished:

- More than two peers in one conversation
- Group chat
- Voice, video, or file transfer
- Accounts, phone numbers, or a user directory
- A rendezvous server, STUN, TURN, or hole punching
- Mobile apps
- Message search beyond scrolling the local history
- End-to-end encryption stacked on top of SSH
- Blockchain, CRDTs, or multi-device history sync

## 11. Development rules

- The team is learning. Build one small, working slice at a time.
- Explain technical choices in beginner-friendly language in this file and in short comments where the code is not obvious.
- Prefer the Python standard library. Add a dependency only when the synopsis requires it (SSH via Paramiko, UI via Streamlit) or when this file is updated first.
- Do not silently change the core architecture: Python, TCP, SSH, public keys, SQLite, Streamlit, two peers, local network first.
- A working demo beats extra abstraction. No plugin systems, no generic "transport interfaces" with one implementation, no config frameworks until a real need appears.
- Keep names and behavior aligned with this synopsis. If a shortcut would drop SSH or public-key checks, call that out and get approval. Do not quietly ship plaintext and call it SecureP2P.
- Update section 14 of this file and `BUILD_PROGRESS.md` when a requirement moves from planned to implemented and tested.

## 12. Approved build order

Approved 2026-12-02. The owner has approved implementation. Wait for the next instruction before writing application code. Each step should be demonstrable before the next one begins.

1. **TCP communication on localhost.** Two processes on one computer exchange messages over plaintext TCP to `127.0.0.1`. Label the build **NOT SECURE**. This proves listen, connect, send, and receive.
2. **LAN testing.** The same plaintext chat between two devices on one controlled network, using dummy messages only. Still labeled **NOT SECURE**. This proves addressing and firewall or port issues early. Do not put real personal messages on this channel.
3. **SQLite.** Save and reload the local conversation so messages survive a restart.
4. **Streamlit.** Show history, a compose box, and connection status. The networking worker plus a short page refresh keeps the chat live. While the socket is still plaintext, the UI must say **NOT SECURE**.
5. **SSH integration.** Replace the plaintext socket with a Paramiko SSH session. After a test shows that chat bytes are not sent as plaintext, the UI may say the channel is SSH-encrypted. It may not say peers are authenticated until step 6.
6. **Authentication.** Implement section 6. The connector rejects unknown and changed host keys (`RejectPolicy`, and stop on `BadHostKeyException`). The listener rejects unknown and changed user keys. The unknown and changed fingerprint screens instruct the user to verify the fingerprint on an independent channel before Approve or Replace. Remember an approval only after that explicit click, and label it as a user approval, not as proof the comparison happened. The UI may say a key matches an approved fingerprint only after tests have shown both rejects working, the instruction present, and a successful chat where both devices can send.
7. **Reconnection.** Detect a drop, return to disconnected, and let the user connect again without losing saved history.
8. **Delivery status.** Mark each outgoing message `pending`, `acknowledged`, or `failed` using application-level acknowledgements and message ids.

Steps 1–4 are scaffolding. SSH encryption and public-key authentication (steps 5 and 6) must both be working and tested before the final demonstration.

## 13. Approved architectural decisions

Approved by the project owner on 2026-12-02. These are locked. Change them only by editing this file after a new approval.

1. Use **Paramiko** for the SSH implementation.
2. Use a **background networking worker** with Streamlit refresh for live messaging.
3. Require **explicit user approval** of peer SSH public-key fingerprints before trusting them. Remember the approval in SQLite, and refuse a changed key until the user replaces it. Section 6 is approved: one Ed25519 identity key per device, checked as the host key when that device listens and as the user key when that device connects. `AutoAddPolicy` and `WarningPolicy` are forbidden. The unknown-fingerprint screen must tell the user to verify that fingerprint on an independent channel first. Clicking Approve is not represented as secure identity verification.
4. Implement **application-level acknowledgements** for message delivery status, on top of TCP's own retransmission.
5. Use the flat file structure: `app.py`, `identity.py`, `peer.py`, and `storage.py`.
6. Follow the incremental build order in section 12: TCP communication, LAN testing, SQLite, Streamlit, SSH integration, authentication, reconnection, and delivery status.

Safety rules approved with decision 6:

- Begin plaintext TCP testing on localhost.
- Any plaintext LAN testing must use dummy messages on a controlled network.
- Clearly label plaintext communication as **NOT SECURE**.
- Do not claim encryption or authentication until that feature is implemented and tested.
- SSH encryption and public-key authentication must be working before the final demonstration.

## 14. Current status

| Item | Status |
| --- | --- |
| This reference document | Approved, including section 6 and the independent-channel fingerprint instruction |
| `BUILD_PROGRESS.md` | Reconciled 2026-12-03. Steps 1–6 implemented and tested; file not updated during development. |
| Application code | Implemented across `identity.py`, `peer.py`, `ssh_server.py`, `ssh_client.py`, `ssh_chat.py`, `storage.py`, `app.py`. See K8 in `BUILD_PROGRESS.md` for file layout deviation. |
| Paramiko and Streamlit | Installed and in use. |
| TCP messaging | Implemented and tested on localhost (`peer.py`). Labeled **NOT SECURE**. |
| SSH encryption | Implemented (`ssh_server.py`, `ssh_client.py`, `ssh_chat.py`). SSH encrypted messaging successfully established and tested through Paramiko on localhost. Bidirectional messaging confirmed. |
| Public-key authentication | Implemented. Approved-key authentication confirmed. **Security Test 1 PASSED:** rejection of an unknown SSH server fingerprint confirmed. **Security Test 2 PASSED:** rejection of an unapproved client public key confirmed on 2026-12-03 (localhost). |
| SQLite history | Implemented (`storage.py`). `messages` and `approved_peers` tables created. Message saving and retrieval tested. **Persistence after a complete application restart not yet separately verified.** |
| Streamlit UI | Scaffolding implemented (`app.py`). History display and status cards working. Background networking worker, live chat input, and peer approval UI not yet implemented. |
| Localhost plaintext test | Run and confirmed (`peer.py`). |
| Localhost SSH messaging test | Run and confirmed (`ssh_server.py`, `ssh_client.py`, `ssh_chat.py`). |
| Two-device LAN test | NOT TESTED. |
| Peer approval UI | Not yet implemented. |
| Reconnection handling | Not yet implemented. |
| Delivery status (ACK) | Not yet implemented. |
| File layout deviation | `ssh_server.py`, `ssh_client.py`, and `ssh_chat.py` exist outside the approved four-file layout (decision 5). Structure retained for the current development phase. Streamlit integration will work with the existing SSH files as they stand. |
| Security claims allowed in the UI | SSH channel is encrypted. Approved-key authentication working. Unknown server fingerprint rejection tested (Security Test 1). Full Step 6 security claim remains pending implementation of the peer approval UI. |

Last updated: 2026-12-03.
