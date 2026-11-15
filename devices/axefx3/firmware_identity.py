"""Recognize exact observed builds without granting write capabilities.

Release numbers and dates alone never establish parameter compatibility.
The Beta 5 fingerprint is a read-only discovery result, not a write profile.
"""
import hashlib

from . import fw33_profile, protocol


BETA5_KEY = '33.00-beta5.20261026'
BETA5_IDENTITY_SHA256 = '15e9277d25e2180599d6d8a9d1fda73373ee592cdc0ce8682a1f7c007b67a616'
RELEASE3300_KEY = '33.00.20261030'
RELEASE3300_IDENTITY_SHA256 = '946a6b36256826887d72b6f5e3263996bab058cdf8144479762e5136115799a3'
RELEASE3301_KEY = '33.01.20261031'
RELEASE3301_IDENTITY_SHA256 = '5cb7d1d51cfd96ce65058e10f33e2e3c9722d57ff0b3c41b07ee7b63d05fb2d7'
RELEASE3302_KEY = '33.02.20261113'
RELEASE3302_IDENTITY_SHA256 = '7f6b964ac95cdab2512926d6f735a32328e133d76475b1aea7e443cd637ee0e5'


def parse_response(reply):
    """Ignore unrelated acknowledgements; retain unknown firmware for rejection."""
    if (type(reply) not in (list, tuple) or len(reply) < 8
            or not protocol.valid_reply(list(reply)) or reply[4] != 8):
        return None
    return tuple(reply)


def identify(reply):
    """Return a known full-response label; unknown replies keep raw fallback."""
    if (type(reply) not in (list, tuple) or not 8 <= len(reply) <= 256
            or any(type(value) is not int or not 0 <= value <= 127 for value in reply)):
        return None
    previous = fw33_profile.identity_key(reply)
    if previous is not None:
        return previous
    return {
        BETA5_IDENTITY_SHA256: BETA5_KEY,
        RELEASE3300_IDENTITY_SHA256: RELEASE3300_KEY,
        RELEASE3301_IDENTITY_SHA256: RELEASE3301_KEY,
        RELEASE3302_IDENTITY_SHA256: RELEASE3302_KEY,
    }.get(hashlib.sha256(bytes(reply)).hexdigest())
