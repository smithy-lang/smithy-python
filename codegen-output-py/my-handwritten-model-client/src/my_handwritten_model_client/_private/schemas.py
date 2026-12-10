from types import MappingProxyType

from smithy_core._schema_compact import StaticOperationSchema, StaticSchema

n0 = "smithy.python.tests.handwritten"
_s0 = "GetItemInput"
_s1 = "smithy.synthetic#originalShapeId"
_s2 = "smithy.python.tests.handwritten#GetItemInput"
_s3 = "smithy.api#input"
_s4 = "id"
_s5 = "ItemStatus"
_s6 = "PENDING"
_s7 = "smithy.api#enumValue"
_s8 = "READY"
_s9 = "FAILED"
_s10 = "GetItemOutput"
_s11 = "smithy.python.tests.handwritten#GetItemOutput"
_s12 = "smithy.api#output"
_s13 = "status"
_s14 = "reason"
_s15 = "ItemList"
_s16 = "member"
_s17 = "ItemNotFound"
_s18 = "smithy.api#error"
_s19 = "client"
_s20 = "message"
_s21 = "ListItemsInput"
_s22 = "smithy.python.tests.handwritten#ListItemsInput"
_s23 = "nextToken"
_s24 = "pageSize"
_s25 = "ListItemsOutput"
_s26 = "smithy.python.tests.handwritten#ListItemsOutput"
_s27 = "items"
_s28 = "GetItem"
_s29 = "smithy.waiters#waitable"
_s30 = "ListItems"
_s31 = "MyHandwrittenModel"
_s32 = "smithy.protocols#rpcv2Cbor"

GET_ITEM_INPUT: StaticSchema = (
    18,
    n0,
    _s0,
    {_s1: _s2, _s3: None},
    (_s4,),
    ((3, 1),),
)

ITEM_STATUS: StaticSchema = (
    14,
    n0,
    _s5,
    0,
    (_s6, _s8, _s9),
    ((-1, {_s7: _s6}), (-1, {_s7: _s8}), (-1, {_s7: _s9})),
)

GET_ITEM_OUTPUT: StaticSchema = (
    18,
    n0,
    _s10,
    {_s1: _s11, _s12: None},
    (_s4, _s13, _s14),
    ((3, 0), (ITEM_STATUS, 0), (3, 0)),
)

ITEM_LIST: StaticSchema = (
    16,
    n0,
    _s15,
    0,
    (_s16,),
    ((3, 0),),
)

ITEM_NOT_FOUND: StaticSchema = (
    18,
    n0,
    _s17,
    {_s18: _s19},
    (_s20,),
    ((3, 0),),
)

LIST_ITEMS_INPUT: StaticSchema = (
    18,
    n0,
    _s21,
    {_s1: _s22, _s3: None},
    (_s23, _s24),
    ((3, 0), (7, 0)),
)

LIST_ITEMS_OUTPUT: StaticSchema = (
    18,
    n0,
    _s25,
    {_s1: _s26, _s12: None},
    (_s27, _s23),
    ((ITEM_LIST, 0), (3, 0)),
)

GET_ITEM: StaticOperationSchema = (
    23,
    n0,
    _s28,
    {
        _s29: MappingProxyType(
            {
                "ItemReady": MappingProxyType(
                    {
                        "documentation": "Waits until the item is ready.",
                        "minDelay": 1,
                        "maxDelay": 5,
                        "acceptors": (
                            MappingProxyType(
                                {
                                    "state": "success",
                                    "matcher": MappingProxyType(
                                        {
                                            "output": MappingProxyType(
                                                {
                                                    "path": "status",
                                                    "expected": "READY",
                                                    "comparator": "stringEquals",
                                                }
                                            )
                                        }
                                    ),
                                }
                            ),
                            MappingProxyType(
                                {
                                    "state": "failure",
                                    "matcher": MappingProxyType(
                                        {
                                            "output": MappingProxyType(
                                                {
                                                    "path": "status",
                                                    "expected": "FAILED",
                                                    "comparator": "stringEquals",
                                                }
                                            )
                                        }
                                    ),
                                    "message": "reason",
                                }
                            ),
                            MappingProxyType(
                                {
                                    "state": "retry",
                                    "matcher": MappingProxyType(
                                        {"errorType": "ItemNotFound"}
                                    ),
                                }
                            ),
                        ),
                    }
                ),
                "ItemDeleted": MappingProxyType(
                    {
                        "acceptors": (
                            MappingProxyType(
                                {
                                    "state": "success",
                                    "matcher": MappingProxyType(
                                        {"errorType": "ItemNotFound"}
                                    ),
                                }
                            ),
                        )
                    }
                ),
            }
        )
    },
    GET_ITEM_INPUT,
    GET_ITEM_OUTPUT,
    (ITEM_NOT_FOUND,),
)

LIST_ITEMS: StaticOperationSchema = (
    23,
    n0,
    _s30,
    0,
    LIST_ITEMS_INPUT,
    LIST_ITEMS_OUTPUT,
    (),
)

MY_HANDWRITTEN_MODEL: StaticSchema = (
    21,
    n0,
    _s31,
    {_s32: MappingProxyType({"http": ("h2", "http/1.1"), "eventStreamHttp": ("h2",)})},
)
