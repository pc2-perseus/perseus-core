from perseus.security import create_rsa_keys, get_public_key, get_private_key
from perseus.logger import production_logger


def initialize_keys():
    """
    Checks if there are RSA keys and if not creates a new pair.
    """
    production_logger.info("PERSEUS checks RSA key pair")
    try:
        get_public_key()
        get_private_key()
        production_logger.info("PERSEUS successfully checked RSA key pair, progressing")
    except FileNotFoundError:
        production_logger.info(
            "PERSEUS cannot find RSA key pair, creating a new one and progressing afterwards"
        )
        create_rsa_keys()
