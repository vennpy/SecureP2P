
import base64
import hashlib
from pathlib import Path

import paramiko
from cryptography.hazmat.primitives.asymmetric import ed25519
from cryptography.hazmat.primitives import serialization


IDENTITY_DIR = Path(__file__).resolve().parent / "identity"
PRIVATE_KEY_PATH = IDENTITY_DIR / "private_key"
PUBLIC_KEY_PATH = IDENTITY_DIR / "public_key.pub"


def generate_identity():
    """Generate and save an Ed25519 identity."""

    IDENTITY_DIR.mkdir(parents=True, exist_ok=True)

    if PRIVATE_KEY_PATH.exists() or PUBLIC_KEY_PATH.exists():
        raise FileExistsError(
            "An identity file already exists. Refusing to overwrite it."
        )

    # Generate Ed25519 private key
    private_key = ed25519.Ed25519PrivateKey.generate()

    # Save private key in OpenSSH format
    private_bytes = private_key.private_bytes(
        encoding=serialization.Encoding.PEM,
        format=serialization.PrivateFormat.OpenSSH,
        encryption_algorithm=serialization.NoEncryption()
    )

    PRIVATE_KEY_PATH.write_bytes(private_bytes)

    # Get the public key in OpenSSH format
    public_key = private_key.public_key()

    public_bytes = public_key.public_bytes(
        encoding=serialization.Encoding.OpenSSH,
        format=serialization.PublicFormat.OpenSSH
    )

    PUBLIC_KEY_PATH.write_bytes(public_bytes + b"\n")

    print("Ed25519 identity generated successfully.")
    print(f"Private key: {PRIVATE_KEY_PATH}")
    print(f"Public key: {PUBLIC_KEY_PATH}")

    return load_private_key()


def load_private_key():
    """Load the existing private identity key."""

    if not PRIVATE_KEY_PATH.exists():
        raise FileNotFoundError(
            "No identity found. Generate one first."
        )

    return paramiko.Ed25519Key.from_private_key_file(
        str(PRIVATE_KEY_PATH)
    )


def get_fingerprint(public_key):
    """Calculate the SHA256 fingerprint of a public key."""

    digest = hashlib.sha256(public_key.asbytes()).digest()
    fingerprint = base64.b64encode(digest).decode("ascii")

    return "SHA256:" + fingerprint.rstrip("=")


if __name__ == "__main__":
    key = generate_identity()

    print("\nYour public-key fingerprint:")
    print(get_fingerprint(key))
