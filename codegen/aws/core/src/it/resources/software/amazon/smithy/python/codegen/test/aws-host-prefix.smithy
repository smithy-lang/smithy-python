$version: "2.0"

namespace example.hostprefix

use aws.api#service
use aws.auth#sigv4
use aws.protocols#restJson1

@restJson1
@sigv4(name: "host-prefix")
@service(sdkId: "Host Prefix", endpointPrefix: "host-prefix")
service HostPrefixService {
    version: "2026-11-30"
    operations: [Ping]
}

@http(method: "POST", uri: "/ping")
@endpoint(hostPrefix: "data.")
operation Ping {}
