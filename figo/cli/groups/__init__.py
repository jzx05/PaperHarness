"""The ``figo`` command groups, in the order pi lists them.

Each module holds a group's parsers (``register``), its handlers, and its
:class:`~figo.cli.catalog.Action` entries (``ACTIONS``) for pi. ``figure``
(``new``, ``resume``) has none: pi runs it as ``/figo-paper``.
"""

from figo.cli.groups import (
    doctor,
    evaluation,
    figure,
    icons,
    image,
    library,
    memory,
    pack,
)

GROUPS = (figure, pack, image, icons, memory, evaluation, library, doctor)
