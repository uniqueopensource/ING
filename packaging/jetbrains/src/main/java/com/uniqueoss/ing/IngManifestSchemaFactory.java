package com.uniqueoss.ing;

import com.intellij.openapi.project.Project;
import com.intellij.openapi.vfs.VirtualFile;
import com.jetbrains.jsonSchema.extension.JsonSchemaFileProvider;
import com.jetbrains.jsonSchema.extension.JsonSchemaProviderFactory;
import com.jetbrains.jsonSchema.extension.SchemaType;
import com.jetbrains.jsonSchema.impl.JsonSchemaVersion;
import org.jetbrains.annotations.NotNull;
import org.jetbrains.annotations.Nullable;

import java.util.List;

/** Only contributes a local schema when the IDE has chosen the ING file type. */
public final class IngManifestSchemaFactory implements JsonSchemaProviderFactory {
    @Override public @NotNull List<JsonSchemaFileProvider> getProviders(@NotNull Project project) {
        return List.of(new Provider());
    }

    static final class Provider implements JsonSchemaFileProvider {
        @Override public boolean isAvailable(@NotNull VirtualFile file) {
            return !file.isDirectory() && file.getFileType() == IngFileType.INSTANCE;
        }

        @Override public @NotNull String getName() {
            return "ING 1 Manifest (local)";
        }

        @Override public @Nullable VirtualFile getSchemaFile() {
            return JsonSchemaProviderFactory.getResourceFile(
                    IngManifestSchemaFactory.class, "/schemas/ing-1-manifest.schema.json");
        }

        @Override public @NotNull SchemaType getSchemaType() {
            return SchemaType.embeddedSchema;
        }

        @Override public @NotNull JsonSchemaVersion getSchemaVersion() {
            return JsonSchemaVersion.SCHEMA_2020_12;
        }
    }
}
