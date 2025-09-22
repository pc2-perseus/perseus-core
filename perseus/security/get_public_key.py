import pathlib


def get_public_key() -> bytes:
    """
    Returns the public RSA key.

    :return: The public RSA key
    :rtype: bytes
    """
    with open(
        f"{pathlib.Path(__file__).parent.resolve()}/keys/id_rsa.pub", "rb"
    ) as file:
        public_key = file.read()
    return public_key
