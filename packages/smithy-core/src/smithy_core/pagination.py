#  Copyright Amazon.com, Inc. or its affiliates. All Rights Reserved.
#  SPDX-License-Identifier: Apache-2.0
"""Iterators over the pages of paginated operations.

Generated clients return these from their `paginate_*` methods. The async
twins are in `smithy_core.aio.pagination`.
"""

from collections.abc import Callable, Iterator, Sequence
from typing import Any

from ._pagination import PaginationState, read_items

__all__ = ["ItemPaginator", "Paginator"]


class Paginator[Page](Iterator[Page]):
    """A single-use iterator over the complete outputs of a paginated operation.

    Each advance sends one request. Nothing is sent before the first advance, and
    nothing is fetched ahead. Pagination ends after a page with no token, or, by
    default, with the same token as its request.
    """

    def __init__(
        self,
        request: object,
        operation: Callable[..., Page],
        plugins: Sequence[Any] | None = None,
        *,
        input_token: str,
        output_token: Sequence[str],
        stop_on_same_token: bool = True,
    ) -> None:
        """
        Args:
            request: The first request. It is copied, not modified.
            operation: Sends one request. It is called with a request and the
                keyword argument `plugins`.
            plugins: Passed to every call of `operation`, each time as a new
                list that ends with a client plugin recording that a paginator made the
                call.
            input_token: The request member that takes the next token.
            output_token: The member names from a page to its next token.
            stop_on_same_token: Whether to end pagination after a page whose
                token equals the one its request sent, including a starting token.
                Set to False to keep requesting pages when tokens repeat.
        """
        self._operation = operation
        self._state = PaginationState(
            request,
            plugins,
            input_token=input_token,
            output_token=output_token,
            stop_on_same_token=stop_on_same_token,
        )

    def __next__(self) -> Page:
        """Request and return the next page."""
        call = self._state.next_call()
        if call is None:
            raise StopIteration
        request, plugins = call
        try:
            page = self._operation(request, plugins=plugins)
            self._state.accept(page)
        except BaseException:
            self._state.stop()
            raise
        return page


class ItemPaginator[Page, Item](Paginator[Page]):
    """A paginator whose pages hold items, which it can also iterate."""

    def __init__(
        self,
        request: object,
        operation: Callable[..., Page],
        plugins: Sequence[Any] | None = None,
        *,
        input_token: str,
        output_token: Sequence[str],
        items: Sequence[str],
        stop_on_same_token: bool = True,
    ) -> None:
        """
        Args:
            request: The first request. It is copied, not modified.
            operation: Sends one request. It is called with a request and the
                keyword argument `plugins`.
            plugins: Passed to every call of `operation`, each time as a new
                list that ends with a client plugin recording that a paginator made the
                call.
            input_token: The request member that takes the next token.
            output_token: The member names from a page to its next token.
            items: The member names from a page to its items.
            stop_on_same_token: Whether to end pagination after a page whose
                token equals the one its request sent, including a starting token.
                Set to False to keep requesting pages when tokens repeat.
        """
        super().__init__(
            request,
            operation,
            plugins,
            input_token=input_token,
            output_token=output_token,
            stop_on_same_token=stop_on_same_token,
        )
        self._items = tuple(items)

    def items(self) -> Iterator[Item]:
        """Iterate the items of the remaining pages.

        A list's items are its elements, and a map's are `(key, value)` tuples.
        The pages come from this paginator, so it advances too.
        """
        for page in self:
            yield from read_items(page, self._items)
