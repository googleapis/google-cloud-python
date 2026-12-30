load("@bazel_tools//tools/build_defs/repo:http.bzl", "http_archive")

_PANDOC_BUILD_FILE = """
filegroup(
    name = "pandoc",
    srcs = ["bin/pandoc"],
    visibility = ["//visibility:public"],
)"""

def gapic_generator_python():

    _maybe(
        http_archive,
        name = "pandoc_linux_arm_64",
        build_file_content = _PANDOC_BUILD_FILE,
        sha256 = "4ef2997ff0fa7f86ada5a217722f4f732293e38518b4442ececce16628bd0e44",
        strip_prefix = "pandoc-3.7.0.2",
        url = "https://github.com/jgm/pandoc/releases/download/3.7.0.2/pandoc-3.7.0.2-linux-arm64.tar.gz",
    )

    _maybe(
        http_archive,
        name = "pandoc_linux_x86_64",
        build_file_content = _PANDOC_BUILD_FILE,
        sha256 = "8f8f67fdd540b6519326b0ac49d5c55c5d5d15e43920e80a086e02c8aff83268",
        strip_prefix = "pandoc-3.7.0.2",
        url = "https://github.com/jgm/pandoc/releases/download/3.7.0.2/pandoc-3.7.0.2-linux-amd64.tar.gz",
    )

    _maybe(
        http_archive,
        name = "pandoc_macOS_arm_64",
        build_file_content = _PANDOC_BUILD_FILE,
        sha256 = "66a579bd8aae83de0bbeba43900953b075a6a3caaa7d1bfc19173e8f95d2ea17",
        strip_prefix = "pandoc-3.7.0.2",
        url = "https://github.com/jgm/pandoc/releases/download/3.7.0.2/pandoc-3.7.0.2-arm64-macOS.zip",
    )

    _maybe(
        http_archive,
        name = "pandoc_macOS_x86_64",
        build_file_content = _PANDOC_BUILD_FILE,
        sha256 = "5495af2c548bd49fe00c28a7f6dadaa1348e6338b92368d3d6e29fd3e16061d1",
        strip_prefix = "pandoc-3.7.0.2",
        url = "https://github.com/jgm/pandoc/releases/download/3.7.0.2/pandoc-3.7.0.2-x86_64-macOS.zip",
    )

    _maybe(
        http_archive,
        name = "pandoc_windows_x86_64",
        build_file_content = _PANDOC_BUILD_FILE,
        sha256 = "14fa62cf39c930958818ecead2a6afe93f6e640cb4f510ffe6f9b486dce0ba13",
        strip_prefix = "pandoc-3.7.0.2",
        url = "https://github.com/jgm/pandoc/releases/download/3.7.0.2/pandoc-3.7.0.2-windows-x86_64.zip",
    )


def gapic_generator_register_toolchains():
    native.register_toolchains(
        "@gapic_generator_python//:pandoc_toolchain_linux_arm_64",
        "@gapic_generator_python//:pandoc_toolchain_linux_x86_64",
        "@gapic_generator_python//:pandoc_toolchain_macOS_arm_64",
        "@gapic_generator_python//:pandoc_toolchain_macOS_x86_64",
        "@gapic_generator_python//:pandoc_toolchain_windows_x86_64",
    )

def _maybe(repo_rule, name, strip_repo_prefix = "", **kwargs):
    if not name.startswith(strip_repo_prefix):
        return
    repo_name = name[len(strip_repo_prefix):]
    if repo_name in native.existing_rules():
        return
    repo_rule(name = repo_name, **kwargs)
