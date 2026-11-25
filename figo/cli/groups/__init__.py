"""The ``figo`` command groups, in the order pi lists them.

Each module holds a group's parsers (``register``), its handlers, and its
:class:`~figo.cli.catalog.Action` entries (``ACTIONS``) for pi. ``figure``
(``new``, ``resume``) has none: pi runs it as ``/figo-paper``; nor has
``edit``'s ``figo edit``, which pi runs as ``/figo-edit``; nor ``poster``
(``figo poster fill``, pi's ``/figo-poster``).
"""

from figo.cli.groups import (
    doctor,
    edit,
    evaluation,
    figure,
    icons,
    image,
    library,
    memory,
    pack,
    poster,
)

GROUPS = (figure, pack, image, edit, poster, icons, memory, evaluation, library, doctor)
