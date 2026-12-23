class Ing < Formula
  desc "Portable requirement graphs and verified local change-impact planning"
  homepage "https://github.com/uniqueopensource/ING"
  url "https://github.com/uniqueopensource/ING/releases/download/v0.1.2/ING-Portable.zip"
  version "0.1.2"
  sha256 "d42e8c1e35a55ee8f199d35c2620831333a6f839555dae859f8f592a2a13265c"
  license "Apache-2.0"

  depends_on "python@3.13"

  def install
    libexec.install "ing.pyz"
    pkgshare.install "README.md", "LICENSE", "SECURITY.md", "QUALIFICATION.md", "examples"
    (bin/"ing").write <<~SH
      #!/bin/sh
      exec "#{Formula["python@3.13"].opt_bin}/python3.13" "#{libexec}/ing.pyz" "$@"
    SH
    chmod 0755, bin/"ing"
  end

  test do
    assert_equal "ING 0.1.2\n", shell_output("#{bin}/ing --version")
    system bin/"ing", "init", "--project", "brew-test", "--out", testpath/"example.ing"
    system bin/"ing", "validate", testpath/"example.ing"
  end
end
