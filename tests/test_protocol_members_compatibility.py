"""Exercise the upstream Python 3.11 branch without claiming a 3.11 run."""
from typing import Protocol
import typing
from unittest.mock import Mock

from fm9.adapter import protocol_members


class Parent(Protocol):
    def read(self): ...


class Child(Parent, Protocol):
    label: str

    def close(self): ...


def test_protocol_members_retains_inherited_methods_and_data():
    assert protocol_members(Child) == {'read', 'label', 'close'}


def test_missing_cached_attribute_uses_the_pre_312_protocol_contract(monkeypatch):
    expected = protocol_members(Child)
    # Deleting on 3.12 would inherit Protocol's empty cached set. Explicit
    # None exercises fallback routing. Replace the helper so the synthetic
    # cache attribute cannot become a real member on Python 3.11 either.
    helper = Mock(return_value=expected)
    monkeypatch.setattr(typing, '_get_protocol_attrs', helper, raising=False)
    monkeypatch.setattr(Child, '__protocol_attrs__', None, raising=False)
    assert protocol_members(Child) == expected
    helper.assert_called_once_with(Child)
