"""Fetch what the program on the home page needs to run in the browser: Python (Pyodide) and packages.

Pinned by SHA-256, kept in website/.cache (not in the repository). Called by build.py; files that are
already there are not fetched again.
"""
import hashlib
import io
import tarfile
import urllib.request
from pathlib import Path

CACHE = Path(__file__).resolve().parent / '.cache'
PYODIDE = 'https://github.com/pyodide/pyodide/releases/download/314.0.8/pyodide-core-314.0.8.tar.bz2'
PYODIDE_SHA = 'ff3e5f9d9bc8e98ff30b99515535fc24d375994f47a978c61975d653e162ca37'
RUNTIME = ['pyodide.js', 'pyodide.asm.mjs', 'pyodide.asm.wasm', 'python_stdlib.zip', 'pyodide-lock.json']
CDN = 'https://cdn.jsdelivr.net/pyodide/v314.0.8/full/'
PYPI = 'https://files.pythonhosted.org/packages/'
WHEELS = {
    'chess-2.1.0-py3-none-any.whl': (PYPI + 'b1/b3/a0b579601946fc2730d32f0685cbd9516ab03934a853830d2dc4c9cef813/chess-2.1.0-py3-none-any.whl',
        'fbdb9b008e15525d47fd7fbdcd36c78df562899b80a4978439a7c29dc1b0ef39'),
    'linkify_it_py-2.2.3-py3-none-any.whl': (PYPI + 'fe/e2/e26daa8172ea1ca04bb6e1f54985f3089b5b1a565de84a0a1b7e28a91c3d/linkify_it_py-2.2.3-py3-none-any.whl',
        '6f559c39c0a40dcb935f3b1e98c7ee6c82d9f1fe6da4d17bdc7be6276b1a647f'),
    'markdown_it_py-4.4.0-py3-none-any.whl': (PYPI + '18/9e/fe8e0e95757f448e97099819bdfcd0efeea28b85abb4944c13fa9165fe16/markdown_it_py-4.4.0-py3-none-any.whl',
        '54aabf22be5c222fb6267aa11bed4c616658c7cee1ba0dc9bd87a1e3258395ad'),
    'mdit_py_plugins-0.8.0-py3-none-any.whl': (PYPI + '14/48/4e237c2bdf843b527a6f5ef23681974335ff92653b5729290d9d44539916/mdit_py_plugins-0.8.0-py3-none-any.whl',
        'f8a0ef23a46fd7f647512f9df77b66aefeabd9909ac0fa384ccfa5619c06f31d'),
    'mdurl-0.1.2-py3-none-any.whl': (PYPI + 'b3/38/89ba8ad64ae25be8de66a6d463314cf1eb366222074cfda9ee839c56a4b4/mdurl-0.1.2-py3-none-any.whl',
        '84008a41e51615a49fc9966191ff91509e3c40b939176e643fd50a5c2196b8f8'),
    'pillow-12.2.0-cp314-cp314-pyemscripten_2026_0_wasm32.whl': (CDN + 'pillow-12.2.0-cp314-cp314-pyemscripten_2026_0_wasm32.whl',
        'e29838b7a756e4ee0f27a9cfa9a387ee0dfa2e9dd44be2dd595130b9f9d93ac3'),
    'platformdirs-4.9.4-py3-none-any.whl': (CDN + 'platformdirs-4.9.4-py3-none-any.whl',
        '1de70d009fc1521dada980ea569604573b6dbf3bc2cd24bbf4a99a2e0da5ce1d'),
    'pygments-2.20.0-py3-none-any.whl': (CDN + 'pygments-2.20.0-py3-none-any.whl',
        '6e0fd0e83d3e725a668aa73110112ffe67e59feb4516eeff3a0b8c12a236462f'),
    'rich-15.0.0-py3-none-any.whl': (PYPI + '82/3b/64d4899d73f91ba49a8c18a8ff3f0ea8f1c1d75481760df8c68ef5235bf5/rich-15.0.0-py3-none-any.whl',
        '33bd4ef74232fb73fe9279a257718407f169c09b78a87ad3d296f548e27de0bb'),
    'textual-8.2.8-py3-none-any.whl': (PYPI + 'fb/be/35261223d9416a0751cdff1c7b4a6f881387218a12d439fe22fefebc8c04/textual-8.2.8-py3-none-any.whl',
        '267375fd402dc8d981457212efa71f0e3365fd17bba144ba9bb3ed7563cb374a'),
    'textual_image-0.14.4-py3-none-any.whl': (PYPI + '74/48/517cf9b8414351105d4b1212cc2279b189bee1d87ab9e823cf53f18ab5ac/textual_image-0.14.4-py3-none-any.whl',
        'd5e1c5f55a67c2b800042da73a8303eb1977f59e6f7526adc65021395b879d78'),
    'typing_extensions-4.15.0-py3-none-any.whl': (CDN + 'typing_extensions-4.15.0-py3-none-any.whl',
        '4fec68770a05408e668a4fa53d6bf4f0f684b9dacf820c7c5d6e97d3ad225e29'),
    'uc_micro_py-2.0.0-py3-none-any.whl': (PYPI + '61/73/d21edf5b204d1467e06500080a50f79d49ef2b997c79123a536d4a17d97c/uc_micro_py-2.0.0-py3-none-any.whl',
        '3603a3859af53e5a39bc7677713c78ea6589ff188d70f4fee165db88e22b242c'),
}


def download(url, sha):
    data = urllib.request.urlopen(url).read()
    if hashlib.sha256(data).hexdigest() != sha:
        raise SystemExit('wrong checksum: ' + url)
    return data


def fetch():
    CACHE.mkdir(exist_ok=True)
    if not all((CACHE / name).exists() for name in RUNTIME):
        with tarfile.open(fileobj=io.BytesIO(download(PYODIDE, PYODIDE_SHA))) as archive:
            for name in RUNTIME:
                (CACHE / name).write_bytes(archive.extractfile('pyodide/' + name).read())
    for name, (url, sha) in WHEELS.items():
        if not (CACHE / name).exists():
            (CACHE / name).write_bytes(download(url, sha))
    return CACHE


if __name__ == '__main__':
    print(fetch())
