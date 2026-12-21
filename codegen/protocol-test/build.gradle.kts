/*
 * Copyright Amazon.com, Inc. or its affiliates. All Rights Reserved.
 *
 * Licensed under the Apache License, Version 2.0 (the "License").
 * You may not use this file except in compliance with the License.
 * A copy of the License is located at
 *
 *  http://aws.amazon.com/apache2.0
 *
 * or in the "license" file accompanying this file. This file is distributed
 * on an "AS IS" BASIS, WITHOUT WARRANTIES OR CONDITIONS OF ANY KIND, either
 * express or implied. See the License for the specific language governing
 * permissions and limitations under the License.
 */

import groovy.json.JsonOutput
import groovy.json.JsonSlurper

description = "Smithy framework errors for Smithy Java"
extra["displayName"] = "Smithy :: Python :: Protocol :: Test"
extra["moduleName"] = "software.amazon.smithy.python.protocol.test"

// TODO: Create a smithy-python protocol convention plugin once we have a better idea of what it looks like
plugins {
    java
    alias(libs.plugins.smithy.gradle.base)
}

repositories {
    mavenLocal()
    mavenCentral()
}

// The default build runs the Python generator only. -PjavaCodegen builds the Java
// generator's output instead, for make codegen-java-python-diff.
val javaCodegen = providers.gradleProperty("javaCodegen").isPresent

dependencies {
    // The Smithy models and traits that the build assembles a projection's model from.
    implementation(libs.smithy.aws.traits)
    implementation(libs.smithy.aws.endpoints)
    implementation(libs.smithy.protocol.traits)
    implementation(libs.smithy.protocol.test.traits)
    implementation(libs.smithy.rules.engine)
    implementation(libs.smithy.smoke.test.traits)
    implementation(libs.smithy.waiters)
    implementation(libs.smithy.aws.protocol.tests)
    implementation(libs.smithy.protocol.tests)
    implementation(libs.smithy.aws.smoke.test.model)

    if (javaCodegen) {
        implementation(project(":core"))
        implementation(project(":aws:core"))
        implementation(project(":plugins:types"))
    }
}

if (javaCodegen) {
    val javaBuildConfig = layout.buildDirectory.file("smithy-build-java.json")

    // Each projection's Java plugin takes the settings of its run plugin's command.
    val writeJavaBuildConfig by tasks.registering {
        inputs.file("smithy-build.json")
        outputs.file(javaBuildConfig)
        doLast {
            @Suppress("UNCHECKED_CAST")
            val config = JsonSlurper().parse(file("smithy-build.json")) as MutableMap<String, Any?>
            @Suppress("UNCHECKED_CAST")
            val projections = config["projections"] as Map<String, MutableMap<String, Any?>>
            for (projection in projections.values) {
                @Suppress("UNCHECKED_CAST")
                val plugins = projection["plugins"] as Map<String, Map<String, Any?>>
                val (name, plugin) = plugins.entries.single()
                @Suppress("UNCHECKED_CAST")
                val command = plugin["command"] as List<String>
                fun option(flag: String) = command[command.indexOf(flag) + 1]
                val settings = linkedMapOf<String, Any?>(
                    "service" to option("--service"),
                    "module" to option("--package"),
                    "moduleVersion" to option("--package-version"),
                )
                val javaPlugin = when (name) {
                    "run::python-client" -> "python-client-codegen"
                    "run::python-types" -> {
                        settings["generateInputsAndOutputs"] = "--include-operation-io" in command
                        "python-type-codegen"
                    }
                    else -> throw GradleException("No Java plugin for $name")
                }
                projection["plugins"] = mapOf(javaPlugin to settings)
            }
            val target = javaBuildConfig.get().asFile
            target.parentFile.mkdirs()
            target.writeText(JsonOutput.prettyPrint(JsonOutput.toJson(config)))
        }
    }

    smithy {
        smithyBuildConfigs.set(files(javaBuildConfig).builtBy(writeJavaBuildConfig))
        outputDirectory.set(layout.buildDirectory.dir("smithyprojections-java"))
    }
}
