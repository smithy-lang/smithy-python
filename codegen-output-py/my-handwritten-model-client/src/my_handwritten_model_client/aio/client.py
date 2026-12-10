from __future__ import annotations

from typing import Unpack, overload

from smithy_core.aio.pagination import AsyncItemPaginator
from smithy_core.aio.waiters import wait_async
from smithy_http.aio.client import AsyncHttpClient

from my_handwritten_model_client import models
from my_handwritten_model_client.aio.config import AsyncConfig, Plugin


class AsyncMyHandwrittenModel(AsyncHttpClient[AsyncConfig]):
    "Client for MyHandwrittenModel."

    @overload
    async def get_item(
        self,
        request: models.GetItemInput | models.GetItemInputDict,
        /,
        *,
        plugins: list[Plugin] | None = None,
    ) -> models.GetItemOutput: ...

    @overload
    async def get_item(
        self,
        /,
        *,
        plugins: list[Plugin] | None = None,
        **kwargs: Unpack[models.GetItemInputDict],
    ) -> models.GetItemOutput:
        """
        Gets an item and its status.

        Args:
            plugins:
                Callables that change the configuration for this call only.

        Returns:
            An instance of `GetItemOutput`.
        """

    async def get_item(
        self, /, *args: object, plugins: list[Plugin] | None = None, **kwargs: object
    ) -> models.GetItemOutput:
        return await self._invoke(
            self._select_input(models.GET_ITEM, args, kwargs),
            models.GET_ITEM,
            [],
            plugins,
        )

    @overload
    async def wait_until_item_deleted(
        self,
        request: models.GetItemInput | models.GetItemInputDict,
        /,
        *,
        plugins: list[Plugin] | None = None,
        max_wait_time: float,
        min_delay: float | None = None,
        max_delay: float | None = None,
    ) -> models.GetItemOutput | None: ...

    @overload
    async def wait_until_item_deleted(
        self,
        /,
        *,
        plugins: list[Plugin] | None = None,
        max_wait_time: float,
        min_delay: float | None = None,
        max_delay: float | None = None,
        **kwargs: Unpack[models.GetItemInputDict],
    ) -> models.GetItemOutput | None:
        """
        Polls `get_item` until the ItemDeleted waiter succeeds or fails.

        Args:
            plugins:
                Callables that change the configuration for each attempt.
            max_wait_time:
                Maximum seconds to wait, including requests.
            min_delay:
                Minimum seconds between attempts. Defaults to 2.
            max_delay:
                Maximum seconds between attempts. Defaults to 120.

        Returns:
            The matching `GetItemOutput`, or None if the waiter succeeded on an
            error.

        Raises:
            ValueError: If a time is invalid.
            WaiterFailureError: If the resource reached a failed state or an
                attempt raised an error the waiter doesn't expect, such as a
                connection error. See `last_error`.
            WaiterTimeoutError: If the waiter didn't finish within
                `max_wait_time`.
        """

    async def wait_until_item_deleted(
        self,
        /,
        *args: object,
        plugins: list[Plugin] | None = None,
        max_wait_time: float,
        min_delay: float | None = None,
        max_delay: float | None = None,
        **kwargs: object,
    ) -> models.GetItemOutput | None:
        return await wait_async(
            self._build_input(
                self._select_input(models.GET_ITEM, args, kwargs),
                models.GET_ITEM,
            ),
            models.GET_ITEM,
            self.get_item,
            "ItemDeleted",
            plugins,
            max_wait_time=max_wait_time,
            min_delay=min_delay,
            max_delay=max_delay,
        )

    @overload
    async def wait_until_item_ready(
        self,
        request: models.GetItemInput | models.GetItemInputDict,
        /,
        *,
        plugins: list[Plugin] | None = None,
        max_wait_time: float,
        min_delay: float | None = None,
        max_delay: float | None = None,
    ) -> models.GetItemOutput | None: ...

    @overload
    async def wait_until_item_ready(
        self,
        /,
        *,
        plugins: list[Plugin] | None = None,
        max_wait_time: float,
        min_delay: float | None = None,
        max_delay: float | None = None,
        **kwargs: Unpack[models.GetItemInputDict],
    ) -> models.GetItemOutput | None:
        """
        Waits until the item is ready.

        Polls `get_item` until the ItemReady waiter succeeds or fails.

        Args:
            plugins:
                Callables that change the configuration for each attempt.
            max_wait_time:
                Maximum seconds to wait, including requests.
            min_delay:
                Minimum seconds between attempts. Defaults to 1.
            max_delay:
                Maximum seconds between attempts. Defaults to 5.

        Returns:
            The matching `GetItemOutput`, or None if the waiter succeeded on an
            error.

        Raises:
            ValueError: If a time is invalid.
            WaiterFailureError: If the resource reached a failed state or an
                attempt raised an error the waiter doesn't expect, such as a
                connection error. See `last_error`.
            WaiterTimeoutError: If the waiter didn't finish within
                `max_wait_time`.
        """

    async def wait_until_item_ready(
        self,
        /,
        *args: object,
        plugins: list[Plugin] | None = None,
        max_wait_time: float,
        min_delay: float | None = None,
        max_delay: float | None = None,
        **kwargs: object,
    ) -> models.GetItemOutput | None:
        return await wait_async(
            self._build_input(
                self._select_input(models.GET_ITEM, args, kwargs),
                models.GET_ITEM,
            ),
            models.GET_ITEM,
            self.get_item,
            "ItemReady",
            plugins,
            max_wait_time=max_wait_time,
            min_delay=min_delay,
            max_delay=max_delay,
        )

    @overload
    async def list_items(
        self,
        request: models.ListItemsInput | models.ListItemsInputDict,
        /,
        *,
        plugins: list[Plugin] | None = None,
    ) -> models.ListItemsOutput: ...

    @overload
    async def list_items(
        self,
        /,
        *,
        plugins: list[Plugin] | None = None,
        **kwargs: Unpack[models.ListItemsInputDict],
    ) -> models.ListItemsOutput:
        """
        Lists items a page at a time.

        Args:
            plugins:
                Callables that change the configuration for this call only.

        Returns:
            An instance of `ListItemsOutput`.
        """

    async def list_items(
        self, /, *args: object, plugins: list[Plugin] | None = None, **kwargs: object
    ) -> models.ListItemsOutput:
        return await self._invoke(
            self._select_input(models.LIST_ITEMS, args, kwargs),
            models.LIST_ITEMS,
            [],
            plugins,
        )

    @overload
    def paginate_list_items(
        self,
        request: models.ListItemsInput | models.ListItemsInputDict,
        /,
        *,
        plugins: list[Plugin] | None = None,
        stop_on_same_token: bool = True,
    ) -> AsyncItemPaginator[models.ListItemsOutput, str]: ...

    @overload
    def paginate_list_items(
        self,
        /,
        *,
        plugins: list[Plugin] | None = None,
        stop_on_same_token: bool = True,
        **kwargs: Unpack[models.ListItemsInputDict],
    ) -> AsyncItemPaginator[models.ListItemsOutput, str]:
        """
        Iterates the pages of the ListItems operation.

        Each page is the output of one call, sent as iteration reaches it. The
        request's token starts the first page. Pagination ends at a page with no
        token or an empty one. By default, it also ends, normally, at a page
        whose token equals the one its request sent, including the starting
        token. `items()` iterates the items of each page instead.

        Args:
            plugins:
                Callables that change the configuration for each call of this
                traversal only.
            stop_on_same_token:
                Whether to end pagination at a page whose token equals, by
                value, the one its request sent. Set to False to keep requesting
                pages when tokens repeat, such as when polling for new results.
                A page with no token, or an empty one, still ends pagination.
                This option is not sent to the service.

        Returns:
            An iterator of `ListItemsOutput` pages.
        """

    def paginate_list_items(
        self,
        /,
        *args: object,
        plugins: list[Plugin] | None = None,
        stop_on_same_token: bool = True,
        **kwargs: object,
    ) -> AsyncItemPaginator[models.ListItemsOutput, str]:
        return AsyncItemPaginator(
            self._build_input(
                self._select_input(models.LIST_ITEMS, args, kwargs),
                models.LIST_ITEMS,
            ),
            self.list_items,
            plugins,
            input_token="next_token",  # noqa: S106 - a member name, not a secret
            output_token=("next_token",),
            items=("items",),
            stop_on_same_token=stop_on_same_token,
        )

    def _new_config(self) -> AsyncConfig:
        return AsyncConfig()
