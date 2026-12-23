import org.jetbrains.intellij.platform.gradle.IntelliJPlatformType
import org.jetbrains.intellij.platform.gradle.TestFrameworkType
import org.jetbrains.intellij.platform.gradle.tasks.VerifyPluginTask

plugins {
    java
    id("org.jetbrains.intellij.platform") version "2.20.1"
}

group = "com.uniqueoss"
version = "0.1.2"

repositories {
    mavenCentral()
    intellijPlatform { defaultRepositories() }
}

dependencies {
    intellijPlatform {
        intellijIdea("2026.2.7")
        bundledPlugin("com.intellij.modules.json")
        testFramework(TestFrameworkType.Platform)
        pluginVerifier("1.411")
    }
    testImplementation("junit:junit:4.13.2")
    testRuntimeOnly("org.opentest4j:opentest4j:1.3.0")
}

java {
    toolchain {
        languageVersion.set(JavaLanguageVersion.of(25))
    }
}

intellijPlatform {
    buildSearchableOptions = false // no settings page
    pluginConfiguration {
        ideaVersion {
            sinceBuild = "262.13339.17"
            untilBuild = "263.9005.84"
        }
    }
    pluginVerification {
        failureLevel = VerifyPluginTask.FailureLevel.ALL
        ides {
            create(IntelliJPlatformType.IntellijIdea, "2026.2.7")
            create(IntelliJPlatformType.IntellijIdea, "2026.3.2")
        }
    }
}

tasks.test {
    testLogging {
        events("passed", "skipped", "failed")
        exceptionFormat = org.gradle.api.tasks.testing.logging.TestExceptionFormat.FULL
    }
}

// BuildPluginTask already places every source under archiveBaseName (ing-jetbrains).
// Preserve the original project's Apache-2.0 license in the distributed plugin root.
tasks.named<org.jetbrains.intellij.platform.gradle.tasks.BuildPluginTask>("buildPlugin") {
    from(layout.projectDirectory.file("LICENSE"))
}
