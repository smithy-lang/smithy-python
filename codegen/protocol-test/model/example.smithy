$version: "2.0"

namespace example

@auth([])
operation GetExample {
    input: GetExampleInput
    output: GetExampleOutput
    errors: [
        ExampleError
    ]
}

/// Input for retrieving an example.
structure GetExampleInput {
    @required
    id: String
}

structure GetExampleOutput {
    example: Example
    value: Value
    events: EventStream
}

/// An example modeled error.
@error("client")
structure ExampleError {
    message: String
    retryAfterSeconds: Integer
}

/// A representative generated structure.
structure Example {
    /// The example name.
    @required
    name: String

    count: PrimitiveInteger = 0

    tags: TagList

    attributes: Attributes

    choice: Value

    status: Status

    code: Code
}

list TagList {
    member: String
}

map Attributes {
    key: String
    value: String
}

/// A representative generated union.
union Value {
    text: String
    number: Integer
    empty: Unit
}

@streaming
union EventStream {
    example: Example
}

enum Status {
    ACTIVE = "active"
    INACTIVE = "inactive"
}

intEnum Code {
    OK = 200
    NOT_FOUND = 404
}
