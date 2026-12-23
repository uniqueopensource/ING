;; Local Guix candidate. No submission or publication.
(use-modules (guix packages)
             (guix download)
             (guix gexp)
             (guix build-system pyproject)
             ((guix licenses) #:prefix license:)
             (gnu packages python-build)
             (gnu packages python-xyz))

(package
  (name "uniqueoss-ing")
  (version "0.1.2")
  (source
   (origin
     (method url-fetch)
     (uri "https://files.pythonhosted.org/packages/ce/f8/54cad32a32eb149f6e5a4e8b5a857ce2aff9f6016f485f5bc7db4a6e14e4/uniqueoss_ing-0.1.2.tar.gz")
     (sha256
      (base32 "0nv16ivcfd7n7va0rbbbcaqx77zyzv99sglh5l9gq1imp760m76g"))))
  (build-system pyproject-build-system)
  (arguments
   (list #:phases
         #~(modify-phases %standard-phases
             (replace 'check
               (lambda* (#:key tests? #:allow-other-keys)
                 (when tests?
                   (setenv "PYTHONPATH" "src")
                   (invoke "python" "-m" "unittest" "discover" "-s" "tests" "-v")))))))
  (native-inputs (list python-setuptools python-wheel python-jsonschema))
  (home-page "https://github.com/uniqueopensource/ING")
  (synopsis "Local requirement graphs and change-impact planning")
  (description "ING validates requirement graphs and captures local file evidence to identify deliverables to reuse, redo, or review.")
  (license license:asl2.0))
