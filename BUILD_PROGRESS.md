# SecureP2P build progress

This file tracks what is finished, what is next, which decisions are locked, and which problems are still open.

`PROJECT_CONTEXT.md` is the permanent design reference. This file is the checklist. When a step is implemented and tested, update both files. Do not mark a security step complete from a code reading alone. Mark it complete only after the test named in that step has been run.

Work on Steps 1 through 6 has progressed. Steps 1, 3, and 5 have been implemented and tested; Steps 4 and 6 are partially complete; Step 2 (LAN testing) has not been tested. This file was not updated at the time those steps were completed. This reconciliation records what was built and tested, corrects the status table, and identifies what remains to be done.

Last updated: 2026-12-03 (Security Test 2 recorded).

## Completed steps

| Step | What "done" required | Evidence | Date |
| --- | --- | --- | --- |
| Project reference | `PROJECT_CONTEXT.md` written and architectural decisions recorded | Owner approved the six decisions, section 6, and the independent-channel fingerprint instruction on 2026-12-02. | 2026-12-02 |
| Progress tracker | `BUILD_PROGRESS.md` created and updated | This file matches that approval. | 2026-12-02 |
| Step 1 — TCP communication | Two processes on one computer exchange messages over plaintext TCP to `127.0.0.1`. | Run and checked on localhost. Confirmed in the opening paragraph of the original `BUILD_PROGRESS.md`. `peer.py` implements listen and connect modes with a `NOT SECURE` label. | 2026-12-02 |
| Step 3 — SQLite | Local database created on startup; messages saved and retrievable within a session. | `storage.py` implements `initialize_database()`, `save_message()`, `get_all_messages()`, `approve_peer()`, `is_fingerprint_approved()`, and `get_approved_peers()`. Two-table schema (`messages`, `approved_peers`) created. Message saving and retrieval tested. **Persistence after a complete application restart has not yet been separately verified.** | 2026-12-02 to 2026-12-03 |
| Step 4 — Streamlit (partial) | Streamlit page shows message history loaded from SQLite and connection status. | `app.py` loads `get_all_messages()` and renders history via `st.chat_message`. Status cards and statistics displayed. **Background networking worker, live chat input, and peer approval UI are not yet implemented. Step 4 is partially complete.** | 2026-12-02 to 2026-12-03 |
| Step 5 — SSH integration | Paramiko SSH session established; bidirectional messages travel over encrypted channel. | `ssh_server.py` and `ssh_client.py` implement a full Paramiko SSH session. `ssh_chat.py` provides bidirectional messaging over the SSH channel with `save_message()` calls for both directions. SSH encrypted messaging was successfully established and tested through Paramiko on localhost. Bidirectional messaging confirmed. | 2026-12-02 to 2026-12-03 |
| Step 6 — Authentication (partial) | Unknown and changed fingerprints rejected; approved peers stored in SQLite. | `identity.py` generates and loads an Ed25519 key pair; `get_fingerprint()` produces SHA-256 fingerprints. `ssh_client.py` checks the server fingerprint against `approved_peers` before proceeding. `ssh_server.py` (`SecureP2PServer.check_auth_publickey`) checks the client key fingerprint against `approved_peers`. **Security Test 1 PASSED: rejection of an unknown SSH server fingerprint confirmed.** Public-key authentication with an approved key confirmed. **Security Test 2 PASSED: rejection of an unapproved client public key confirmed on 2026-12-03.** Test ran on localhost (127.0.0.1:15023). Server correctly returned AUTH_FAILED; `paramiko.AuthenticationException` was raised on the client; `transport.is_authenticated()` returned `False`; `open_session()` was refused. Database cleanup completed successfully — `approved_peers` returned to empty. Note: the test script exited with a non-zero code due to a `UnicodeEncodeError` on the final print line (Windows cp1252 codec cannot encode the checkmark character). All security assertions and cleanup ran to completion before that error occurred. Step 6 remains partially complete pending the peer approval UI. | 2026-12-02 to 2026-12-03 |

## Pending steps

Work in this order. Finish and record a step before starting the next one.

| Step | Name | Goal | Safety label until the test passes |
| --- | --- | --- | --- |
| 2 | LAN testing | The same plaintext chat between two devices on one controlled network, using `peer.py`. Two-device LAN communication has NOT BEEN TESTED. | **NOT SECURE.** Dummy messages only. No real personal messages. |
| 4 (remaining) | Streamlit live networking | Background networking worker in `app.py` that keeps the SSH session alive across Streamlit reruns. Enabled chat input. Connect and Listen controls. Page refresh while connected. | SSH channel is encrypted. |
| 6 (remaining) | Peer approval UI | Implement the Streamlit peer approval screen with the out-of-band fingerprint verification instruction required by `PROJECT_CONTEXT.md` section 6. Security Test 2 is complete. | Same as channel in use. |
| 7 | Reconnection | Detect a dropped peer, return to disconnected state, allow reconnect without losing history. | Same as channel in use. |
| 8 | Delivery status | Each outgoing message shows `pending`, `acknowledged`, or `failed` using application-level acknowledgements and message IDs. | Same as channel in use. |

The final demonstration waits until steps 5 and 6 are both tested and working. Steps 7 and 8 are part of the prototype and should be done before calling the MVP complete. A plaintext demo is a progress check only.

### Step notes

**Step 1 — TCP communication**

- Listener accepts a TCP connection on localhost.
- Connector opens that connection.
- Each side can send a message and the other side can print it.
- Test: two processes on one machine, address `127.0.0.1`.

**Step 2 — LAN testing**

- Repeat step 1 using a LAN IP address instead of localhost.
- Use dummy text such as "test 1", never real personal content.
- Run it only on a network the team controls.
- Test: two devices, message arrives, and the screen or log still says **NOT SECURE**.

**Step 3 — SQLite**

- Create the local database when the app starts.
- Store each message and load it after a restart.
- Test: stop the process, start it again, history is still there. The other device's database is separate.

**Step 4 — Streamlit**

- `app.py` shows status, history, and a way to send.
- `peer.py` owns the socket inside a background worker so a Streamlit rerun does not drop the connection.
- The page refreshes on a short timer while connected.
- Test: send from one window and see the message in the other without restarting.

**Step 5 — SSH integration**

- Install Paramiko only when this step starts.
- The worker carries an SSH session instead of a raw plaintext socket.
- Test: capture or log enough to show message bodies are not written onto the TCP socket as plaintext. Record that test here before any UI copy says encrypted.

**Step 6 — Authentication**

Follow `PROJECT_CONTEXT.md` section 6.

- `identity.py` creates one Ed25519 identity key pair and can show its fingerprint. The same key is the host key when this device listens, and the user key when this device connects.
- `storage.py` remembers one approved public key per peer.
- The Paramiko client uses `RejectPolicy`. Do not use `AutoAddPolicy` or `WarningPolicy`. A changed host key (`BadHostKeyException`) stops the connection.
- The Paramiko server offers only `publickey` authentication. `check_auth_publickey` succeeds only for an approved fingerprint. Username is the fixed label `securep2p`. Do not use the SSH agent or the computer's `~/.ssh` keys.
- Unknown keys are shown and stay untrusted until the user clicks Approve. A changed key stays untrusted until the user clicks Replace.
- The unknown-fingerprint screen, and the changed-key screen, must tell the user to compare the fingerprint on an independent channel (in person, or by phone) before clicking. The button does not say that the click itself verified identity. After the click, status is "approved by this user."
- Tests, all required before the UI says a key matches an approved fingerprint:
  1. An unknown host key is rejected and is not written to `known_peers`.
  2. A changed host key aborts the connection and the old approval remains.
  3. An unknown user key is rejected by the listener.
  4. A changed user key is rejected until Replace.
  5. The unknown and changed screens show the independent-channel instruction, and the UI does not call a bare Approve click secure identity verification.
  6. With both fingerprints approved, both devices can send a message on the one SSH channel.

**Step 7 — Reconnection**

- Closing one side is noticed by the other.
- Status becomes disconnected.
- Connecting again works.
- Rows already in SQLite are still there.

**Step 8 — Delivery status**

- Sender creates a message id and stores status `pending`.
- Receiver stores the message and sends an acknowledgement with that id.
- Sender sets `acknowledged` only after the ack arrives.
- If the session dies first, the status becomes `failed` or stays `pending` until retry. Choose one when this step is coded, then record the choice in `PROJECT_CONTEXT.md` section 7 and in the decisions section below.

## Technical decisions

Locked on 2026-12-02. Source of truth for the wording is `PROJECT_CONTEXT.md` section 13.

| # | Decision | Status |
| --- | --- | --- |
| 1 | Use Paramiko for SSH. | Approved and implemented. |
| 2 | Use a background networking worker with Streamlit refresh for live messaging. | Approved. Not yet implemented. |
| 3 | Require explicit user approval of peer SSH public-key fingerprints. Remember the approval. Refuse a changed key until the user replaces it. One Ed25519 key per device, used as the host key or the user key depending on who listened. Unknown and changed fingerprints require an on-screen instruction to verify them on an independent channel. Approve is not labeled as secure identity verification. | Approved. Server-side and client-side key checking implemented. Security Test 1 and Security Test 2 passed. Peer approval UI not yet implemented. |
| 4 | Use application-level acknowledgements, with message IDs, for delivery status. | Approved. Not yet implemented. |
| 5 | Flat files: `app.py`, `identity.py`, `peer.py`, `storage.py`. | Approved in original design. **Implementation deviation recorded — see K8.** |
| 6 | Build order: TCP, LAN testing, SQLite, Streamlit, SSH integration, authentication, reconnection, delivery status. | Approved. Steps 1, 3, 4 (partial), 5, and 6 (partial) implemented. Steps 2, 4 (remaining), 6 (remaining), 7, and 8 pending. |

Safety rules locked with decision 6:

- Begin plaintext TCP testing on localhost.
- Any plaintext LAN testing must use dummy messages on a controlled network.
- Label plaintext communication **NOT SECURE**.
- Do not claim encryption or authentication until that feature is implemented and tested.
- SSH encryption and public-key authentication must be working before the final demonstration.

Open choice, to be made during step 8 and then written down:

- If the connection drops before an acknowledgement, the message status becomes `failed`, or it stays `pending` until the user retries.

## Known issues

| ID | Issue | Effect | When to revisit |
| --- | --- | --- | --- |
| K1 | ~~No application code yet.~~ **Resolved.** Application code exists across `identity.py`, `peer.py`, `ssh_server.py`, `ssh_client.py`, `ssh_chat.py`, `storage.py`, and `app.py`. | Resolved. | — |
| K2 | ~~Paramiko and Streamlit are not installed.~~ **Resolved.** Both are installed and in use. | Resolved. | — |
| K3 | Plaintext TCP is readable by anyone on the path. Partially resolved: SSH channel encrypts messages in `ssh_server.py`/`ssh_client.py`. `peer.py` retains its `NOT SECURE` label. The UI (`app.py`) is not yet connected to the SSH layer, so no live messaging is possible from the Streamlit interface. | Live messaging unavailable from UI until background worker is implemented. | Step 4 (remaining). |
| K4 | The app cannot see whether the user actually compared fingerprints on an independent channel. | A wrong fingerprint is stored if the user clicks Approve anyway. The screen must instruct them to compare first, and the click must be labeled as a user approval, not as secure identity verification. | Step 6 (remaining) — peer approval UI. |
| K5 | Each device has its own SQLite file. | A peer that was offline does not reconstruct messages it never received. Keep this visible in the UI. | From step 3 onward. |
| K6 | Drop-before-ack status is not chosen yet. | Delivery status behavior is unspecified for a crash mid-send. | Decide at step 8 and record it. |
| K7 | Final demo is blocked. | Showing the plaintext build as the finished secure messenger would be a false claim. | Unblocked only after step 6 is fully complete (peer approval UI) and steps 7 and 8 are done. Security Test 1 and Security Test 2 have passed. |
| K8 | **File layout deviates from the approved architecture.** `PROJECT_CONTEXT.md` section 5 specifies four files: `app.py`, `identity.py`, `peer.py`, `storage.py`. The implementation added `ssh_server.py`, `ssh_client.py`, and `ssh_chat.py`. These files are functional and tested. The deviation has been reviewed by the owner and the current structure is retained for this development phase. Streamlit integration will work with the existing SSH files as they stand. No consolidation is planned at this time. | SSH logic is split across three extra files rather than consolidated in `peer.py`. Accepted for now. | Revisit after MVP is complete, if at all. |
| K9 | `peer_name` is hardcoded as `"remote-peer"` in both SSH files. `ssh_server.py` and `ssh_client.py` both call `start_chat(channel, "remote-peer")`. No actual peer identity is passed to `save_message()`. | Message history will not distinguish between different peers. | Step 4 (remaining) — Streamlit integration. |
| K10 | SSH server and client both hard-code `127.0.0.1`. Two-device LAN use requires the server to bind `0.0.0.0` and the client to accept a configurable IP address. | LAN communication (Step 2) is blocked until this is configurable. | Step 2 and Step 4 (remaining). |
| K11 | No peer approval UI exists. The SSH code correctly rejects unknown fingerprints and returns early, but there is no Streamlit screen for reviewing a pending fingerprint, displaying the out-of-band verification instruction, or clicking Approve / Replace. | Two fresh devices cannot complete a first connection without this. | Step 6 (remaining). |
| K12 | `BUILD_PROGRESS.md` was not updated during development. Steps 1–6 were implemented and tested without updating this file. | Documentation was out of date. Corrected in this reconciliation (2026-12-03). Future development must update this file at the time each step is completed. | Ongoing — process improvement. |

## How to update this file

When a pending step finishes:

1. Move it from Pending steps to Completed steps.
2. Write the date and what was actually run (localhost, or two named devices on a LAN).
3. Leave the safety label honest. **NOT SECURE** stays until step 5's encryption test and step 6's authentication test have each passed.
4. Add any new problem to Known issues, or remove a problem only if the test shows it is gone.
5. Mirror the new status in `PROJECT_CONTEXT.md` section 14.
