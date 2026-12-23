package com.uniqueoss.ing;

import com.intellij.json.JsonFileType;
import com.intellij.json.JsonLanguage;
import org.jetbrains.annotations.NotNull;

/** Secondary JSON file type; never replaces the IDE's ordinary .json association. */
public final class IngFileType extends JsonFileType {
    public static final IngFileType INSTANCE = new IngFileType();

    private IngFileType() {
        super(JsonLanguage.INSTANCE, true);
    }

    @Override public @NotNull String getName() {
        return "ING Manifest";
    }

    @Override public @NotNull String getDescription() {
        return "ING requirement graph manifest (JSON)";
    }

    @Override public @NotNull String getDefaultExtension() {
        return "ing";
    }
}
