$version: "2.0"

namespace example.cheeseshop

use smithy.protocols#rpcv2Json
use smithy.waiters#waitable

/// Purveyors of fine cheese.
@rpcv2Json
@paginated(inputToken: "nextToken", outputToken: "nextToken", pageSize: "maxResults")
service CheeseShop {
    version: "1972-11-30"
    operations: [ListCheeses, OrderCheese, GetOrder]
}

/// Lists the cheeses the shop claims to sell.
@readonly
@paginated(items: "cheeses")
operation ListCheeses {
    input := {
        nextToken: String
        maxResults: Integer
    }

    output := {
        nextToken: String

        @required
        cheeses: CheeseNames
    }
}

list CheeseNames {
    member: String
}

/// Orders a cheese, if there is any.
operation OrderCheese {
    input := {
        @required
        cheese: String

        /// Gift wrapping for the order.
        wrapping: Wrapping

        @idempotencyToken
        clientToken: String
    }

    output := {
        @required
        orderId: String
    }

    errors: [OutOfStock]
}

structure Wrapping {
    @required
    paper: String

    ribbon: String
}

/// Gets the status of an order.
@readonly
@waitable(
    OrderReady: {
        documentation: "Waits until an order is ready to collect."
        acceptors: [
            {
                state: "success"
                matcher: {
                    output: { path: "status", expected: "READY", comparator: "stringEquals" }
                }
            }
        ]
    }
)
operation GetOrder {
    input := {
        @required
        orderId: String
    }

    output := {
        @required
        status: OrderStatus
    }
}

enum OrderStatus {
    WRAPPING
    READY
}

/// The shop doesn't have the cheese.
@error("client")
structure OutOfStock {
    @required
    message: String
}
