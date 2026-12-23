# Candidate for the unchanged public 0.1.2 sdist. Not yet built with Nix.
{ pkgs ? import <nixpkgs> {} }:
let
  python = pkgs.python313;
  ps = pkgs.python313Packages;
in
ps.buildPythonApplication rec {
  pname = "uniqueoss-ing";
  version = "0.1.2";
  pyproject = true;

  src = pkgs.fetchurl {
    url = "https://files.pythonhosted.org/packages/ce/f8/54cad32a32eb149f6e5a4e8b5a857ce2aff9f6016f485f5bc7db4a6e14e4/uniqueoss_ing-0.1.2.tar.gz";
    hash = "sha256-z5wKzLk1BvwSLZA+ndL+/p/TsWJrrQzUPvY0x3Y0YVs=";
  };

  build-system = [ ps.setuptools ps.wheel ];
  nativeCheckInputs = [ ps.jsonschema ];

  doCheck = true;
  checkPhase = ''
    runHook preCheck
    PYTHONPATH=src ${python.interpreter} -m unittest discover -s tests -v
    runHook postCheck
  '';

  doInstallCheck = true;
  installCheckPhase = ''
    runHook preInstallCheck
    ${python.interpreter} ${../smoke.py} "$out/bin/ing"
    runHook postInstallCheck
  '';

  meta = with pkgs.lib; {
    description = "Portable requirement graphs and verified local change-impact planning";
    homepage = "https://github.com/uniqueopensource/ING";
    license = licenses.asl20;
    mainProgram = "ing";
    platforms = platforms.unix;
  };
}
