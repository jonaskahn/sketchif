# SPDX-License-Identifier: GPL-3.0-only
# Copyright (C) 2026 jonaskahn
"""Files of the project: icons, fonts and licences."""


def read_inside(name, folders):
    """The file, but only from inside one of the folders."""
    for folder in folders:
        path = (folder / str(name)).resolve()
        if path.is_relative_to(folder.resolve()) and path.is_file():
            return path.read_bytes()
    return None
