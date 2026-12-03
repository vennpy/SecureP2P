# SecureP2P build progress

This file tracks what is finished, what is next, which decisions are locked, and which problems are still open.

`PROJECT_CONTEXT.md` is the permanent design reference. This file is the checklist. When a step is implemented and tested, update both files. Do not mark a security step complete from a code reading alone. Mark it complete only after the test named in that step has been run.

Step 1, a one-message plaintext TCP exchange on localhost, has been run and checked. LAN communication, SQLite, the Streamlit UI, SSH, and public-key authentication are still pending. Paramiko and Streamlit are approved and not installed yet.

Last updated: 2026-12-02.

## Completed steps

| Step | What "done" required | Evidence | Date |
| --- | --- | --- | --- |
| Project reference | `PROJECT_CONTEXT.md` written and architectural decisions recorded | Owner approved the six decisions, section 6, and the independent-channel fingerprint instruction on 2026-12-02. | 2026-12-02 |
| Progress tracker | `BUILD_PROGRESS.md` created and updated | This file matches that approval. Application code waits for the owner's next instruction. | 2026-12-02 |

No networking, storage, UI, encryption, or authentication work is complete.

## Pending steps

Work in this order. Finish and record a step before starting the next one. Implementation is approved. Wait for the owner's next instruction before writing application code.

| Step | Name | Goal | Safety label until the test passes |
| --- | --- | --- | --- |
| 1 | TCP communication | Two processes on one computer exchange messages over plaintext TCP to `127.0.0.1`. | **NOT SECURE.** Localhost only. |
| 2 | LAN testing | The same plaintext chat between two devices on one controlled network. | **NOT SECURE.** Dummy messages only. No real personal messages. |
| 3 | SQLite | Save messages locally and show them again after a restart. | **NOT SECURE** while the socket is still plaintext. |
| 4 | Streamlit | Chat screen, compose box, connection status, background networking worker, short page refresh. | UI must show **NOT SECURE** while plaintext. |
| 5 | SSH integration | Paramiko SSH session replaces the plaintext socket. | May say "SSH-encrypted" only after a test shows chat bytes are not plaintext. May not say "authenticated" yet. |
| 6 | Authentication | One identity key per device. Connector rejects unknown and changed host keys. Listener rejects unknown and changed user keys. The screen tells the user to verify an unknown fingerprint on an independent channel before Approve or Replace. The click is stored as a user approval, not as proof of that check. | May say a key matches an approved fingerprint only after both reject tests pass, the instruction is visible, and both devices can send. |
| 7 | Reconnection | A dropped peer returns to disconnected, then the user can connect again. Saved history remains. | Same security label as the channel actually in use. |
| 8 | Delivery status | Each outgoing message shows `pending`, `acknowledged`, or `failed` from an application-level acknowledgement. | Same security label as the channel actually in use. |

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
| 1 | Use Paramiko for SSH. | Approved. Not installed. |
| 2 | Use a background networking worker with Streamlit refresh for live messaging. | Approved. Not implemented. |
| 3 | Require explicit user approval of peer SSH public-key fingerprints. Remember the approval. Refuse a changed key until the user replaces it. One Ed25519 key per device, used as the host key or the user key depending on who listened. Unknown and changed fingerprints require an on-screen instruction to verify them on an independent channel. Approve is not labeled as secure identity verification. | Approved. Not implemented. |
| 4 | Use application-level acknowledgements, with message ids, for delivery status. | Approved. Not implemented. |
| 5 | Flat files: `app.py`, `identity.py`, `peer.py`, `storage.py`. | Approved. Files not created. |
| 6 | Build order: TCP, LAN testing, SQLite, Streamlit, SSH integration, authentication, reconnection, delivery status. | Approved. Not started. |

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
| K1 | No application code yet. | There is nothing to run or test. | Step 1, after document approval. |
| K2 | Paramiko and Streamlit are not installed. | SSH and the UI cannot run. | Install Paramiko at step 5 and Streamlit at step 4. Do not install them early. |
| K3 | Plaintext TCP is readable by anyone on the path. | A LAN test can leak whatever text is sent. | Steps 1–4. Mitigated by localhost first, then dummy messages on a controlled network, and a **NOT SECURE** label. Removed only after step 5 is tested. |
| K4 | The app cannot see whether the user actually compared fingerprints on an independent channel. | A wrong fingerprint is stored if the user clicks Approve anyway. The screen must instruct them to compare first, and the click must be labeled as a user approval, not as secure identity verification. | Step 6. |
| K5 | Each device has its own SQLite file. | A peer that was offline does not reconstruct messages it never received. | Keep this visible in the UI from step 3 onward. |
| K6 | Drop-before-ack status is not chosen yet. | Delivery status behavior is unspecified for a crash mid-send. | Decide at step 8 and record it. |
| K7 | Final demo is blocked. | Showing the plaintext build as the finished secure messenger would be a false claim. | Unblocked only after steps 5 and 6 pass their tests. |

## How to update this file

When a pending step finishes:

1. Move it from Pending steps to Completed steps.
2. Write the date and what was actually run (localhost, or two named devices on a LAN).
3. Leave the safety label honest. **NOT SECURE** stays until step 5's encryption test and step 6's authentication test have each passed.
4. Add any new problem to Known issues, or remove a problem only if the test shows it is gone.
5. Mirror the new status in `PROJECT_CONTEXT.md` section 14.
