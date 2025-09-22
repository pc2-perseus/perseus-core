def tail(filename: str, n: int, offset: int = 0, buffer_size: int = 1024) -> list[str]:
    """
    Reads the last n lines of a file with an optional offset without reading the entire file.

    :param filename: The path to the file
    :type filename: str
    :param n: The number of lines to be read
    :type n: int
    :param offset: The number of lines to be skipped from the end of the file
    :type offset: int
    :param buffer_size: The block size used when reading backwards (in bytes)
    :type buffer_size: int
    :return: A list of strings with the last n lines minus the offset
    :rtype: list[str]
    """
    with open(filename, "rb") as f:
        f.seek(0, 2)  # Gehe zum Ende der Datei
        file_size = f.tell()
        lines = []
        buffer = ""
        block_end = file_size
        remaining_lines = n + offset

        while remaining_lines > 0 and block_end > 0:
            # Bestimme die Größe des Blocks, der gelesen werden soll
            block_start = max(0, block_end - buffer_size)
            f.seek(block_start)
            block = f.read(block_end - block_start).decode("utf-8", errors="ignore")

            # Aktuellen Block vorne an den bisherigen Buffer anfügen
            buffer = block + buffer
            block_end = block_start

            # Zeilen im Buffer splitten
            lines_in_buffer = buffer.splitlines()

            # Falls wir nicht am Anfang der Datei sind, ist die erste Zeile evtl. unvollständig
            if block_start > 0:
                buffer = lines_in_buffer.pop(
                    0
                )  # Unvollständige Zeile für den nächsten Block behalten
            else:
                buffer = ""  # Am Anfang der Datei ist die Zeile komplett

            # Gefundene Zeilen hinzufügen und die Anzahl der verbleibenden Zeilen anpassen
            lines = lines_in_buffer + lines
            remaining_lines -= len(lines_in_buffer)

        # Die letzten `n` Zeilen abzüglich des Offsets zurückgeben
        return lines[-(n + offset) : -offset or None]
