import pathlib

from cryptography.hazmat.primitives import serialization
from cryptography.hazmat.primitives.asymmetric import rsa


def create_rsa_keys():
    """
    Generates a new RSA key pair
    """
    key = rsa.generate_private_key(public_exponent=65537, key_size=4096)

    private_key = key.private_bytes(
        serialization.Encoding.PEM,
        serialization.PrivateFormat.PKCS8,
        serialization.NoEncryption(),
    )

    public_key = key.public_key().public_bytes(
        serialization.Encoding.PEM, serialization.PublicFormat.SubjectPublicKeyInfo
    )

    with open(f"{pathlib.Path(__file__).parent.resolve()}/keys/id_rsa", "wb") as f:
        f.write(private_key)

    with open(f"{pathlib.Path(__file__).parent.resolve()}/keys/id_rsa.pub", "wb") as f:
        f.write(public_key)
