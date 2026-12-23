package com.uniqueoss.ing;

import com.intellij.json.JsonFileType;
import com.intellij.json.JsonLanguage;
import com.intellij.psi.PsiFile;
import com.intellij.testFramework.fixtures.BasePlatformTestCase;
import com.jetbrains.jsonSchema.ide.JsonSchemaService;
import com.jetbrains.jsonSchema.impl.JsonSchemaVersion;

/** Real IntelliJ Platform fixture; no mocked editor or fake plugin install. */
public final class IngManifestPluginTest extends BasePlatformTestCase {
    private static final String VALID = """
        {"format":"ing/1","project":"example","requirements":[{"id":"r","text":"Report"}],
         "sources":[],"tasks":[{"id":"t","requirements":["r"],"sources":[],"depends_on":[],
         "artifact":"report.txt","checks":[{"kind":"nonempty"}]}]}
        """;

    public void testIngFileAssociationAndEmbeddedSchema() {
        PsiFile manifest = myFixture.addFileToProject("fixture.ing", VALID);
        myFixture.configureFromExistingVirtualFile(manifest.getVirtualFile());
        PsiFile file = myFixture.getFile();
        assertSame(IngFileType.INSTANCE, file.getFileType());
        assertSame(JsonLanguage.INSTANCE, file.getLanguage());
        IngManifestSchemaFactory.Provider provider = new IngManifestSchemaFactory.Provider();
        assertTrue(provider.isAvailable(file.getVirtualFile()));
        assertNotNull(provider.getSchemaFile());
        assertNull(provider.getRemoteSource());
        assertEquals(JsonSchemaVersion.SCHEMA_2020_12, provider.getSchemaVersion());
        assertTrue(JsonSchemaService.Impl.get(getProject())
                .getSchemaFilesForFile(file.getVirtualFile()).contains(provider.getSchemaFile()));
    }

    public void testOrdinaryJsonIsNotRemappedOrSelected() {
        PsiFile file = myFixture.addFileToProject("unrelated.json", "{ }");
        assertSame(JsonFileType.INSTANCE, file.getFileType());
        assertFalse(new IngManifestSchemaFactory.Provider().isAvailable(file.getVirtualFile()));
    }

    public void testCompletionFromBundledSchema() {
        myFixture.configureByText("completion.ing", "{\"<caret>\"}");
        myFixture.completeBasic();
        var items = myFixture.getLookupElementStrings();
        assertNotNull(items);
        assertTrue(items.containsAll(java.util.List.of("format", "project", "requirements", "sources", "tasks")));
    }
}
