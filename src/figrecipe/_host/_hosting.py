#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""Is figrecipe running inside a host that serves many people?

On a researcher's own machine figrecipe may use whatever that machine offers.
Inside a host (a Django site that mounts the editor or the REST API), one
process works for many people, so a figure may use only what belongs to its
own project. The answer comes from the process and its settings, never from a
request, and an unclear answer means "yes, a host".
"""

import os
import sys

#: The settings module of figrecipe's own local editor.
STANDALONE_SETTINGS = "figrecipe._django.settings"


class HostRefusal(ValueError):
    """A figure asks for something that is not offered here; the text says what."""


def is_hosted() -> bool:
    """True when this process belongs to a host rather than to one researcher.

    * ``FIGRECIPE_HOSTED`` set to anything but empty or ``0`` declares a host.
      A worker process without Django settings uses it. It can only declare a
      host, never deny one.
    * Django settings in use: a host, unless they say
      ``SCITEX_APP_MODE = "standalone"``.
    * Otherwise: not a host.
    """
    if os.environ.get("FIGRECIPE_HOSTED", "").strip() not in ("", "0"):
        return True
    named = os.environ.get("DJANGO_SETTINGS_MODULE", "")
    conf = sys.modules.get("django.conf")
    if conf is None:
        # Django is not loaded, but the environment names a site's settings:
        # a helper process of that site.
        return bool(named) and named != STANDALONE_SETTINGS
    try:
        if not named and not conf.settings.configured:
            return False
        return getattr(conf.settings, "SCITEX_APP_MODE", "hub") != "standalone"
    except Exception:  # settings that cannot be read prove nothing
        return True


__all__ = ["HostRefusal", "STANDALONE_SETTINGS", "is_hosted"]

# EOF
