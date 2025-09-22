import pathlib


def get_private_key() -> bytes:
    """
    Returns the private RSA key.

    :return: The private RSA key
    :rtype: bytes
    """
    with open(f"{pathlib.Path(__file__).parent.resolve()}/keys/id_rsa", "rb") as file:
        private_key = file.read()
    return private_key
