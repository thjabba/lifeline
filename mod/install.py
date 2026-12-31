"""Installs Free Rio. Normally started by Install.cmd.

    python install.py --folder <folder> --iso <Lifeline USA .iso>    from the disc image
    python install.py --folder <folder>                              into a folder where S95Sedan's port is already installed
    --exe FILE       use this lifeline.exe (for example one you built) instead of the released one
    --skip-model     everything except the 17 GB language model
    --check          only verify an installation

Everything stays inside <folder>. The mod lives in <folder>/rio and replaces lifeline.exe (the original is kept as lifeline.original.exe).
Interrupted? Run it again: finished downloads are kept, partial ones resume.
"""
import argparse, hashlib, json, os, shutil, subprocess, sys, tempfile, zipfile

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
import datapack

GITHUB, HF = 'https://github.com/', 'https://huggingface.co/'
ISO_BYTES = 3777593344
# name: (address, bytes, sha256)
PORT = ('port-installer.exe', GITHUB + 'S95Sedan/lifeline/releases/download/v1.0.2/installer-v1.0.2-windows-x86_64.exe', 112808960, '4276dd37158c7265f035fac1dad412a8882516db7ec3c3322dd3208fbd4f2ff9')
GAME = ('lifeline-rio.exe', GITHUB + 'thjabba/lifeline/releases/download/v0.1.0/lifeline-rio.exe', 7235584, 'd3c20d20e10bb02fcd3e51505d53e2ae9a8d76f5da541d2d4a4686d9774967a1')
ORT = ('onnxruntime-win-x64-1.32.0.zip', GITHUB + 'microsoft/onnxruntime/releases/download/v1.32.0/onnxruntime-win-x64-1.32.0.zip', 96945131, 'aaa1d04fcf86bd31e84b90bc0cbde80e632bd0720dcc5d8ba05c4fe45c09d127')
# Microsoft's C++ runtime, signed by Microsoft. A clean Windows may not have it; these copies stay in our folder.
RUNTIME = ('msvc_runtime-14.51.36231-cp314-cp314-win_amd64.whl', 'https://files.pythonhosted.org/packages/57/99/0571bb13baed5596b7b941254a51ed1bb70fa81e6f8d2bac25b104a84aa3/msvc_runtime-14.51.36231-cp314-cp314-win_amd64.whl', 2110765, '55a017355394fa78f87dbab6967cf2131398671ca0a77f8c97dadfc6c6f3de38')
RUNTIME_FILES = ('msvcp140.dll', 'msvcp140_1.dll', 'vcruntime140.dll', 'vcruntime140_1.dll')
DRIVER = 580   # the oldest NVIDIA driver branch for CUDA 13
LLAMA = [
    ('llama-b13678-bin-win-cuda-13.5-x64.zip', GITHUB + 'ggml-org/llama.cpp/releases/download/b13678/llama-b13678-bin-win-cuda-13.5-x64.zip', 241025822, '1bba3aa0785ee699e037322b0c493a4d0e78f8800d3698992e6132723f18dee7'),
    ('cudart-llama-bin-win-cuda-13.5-x64.zip', GITHUB + 'ggml-org/llama.cpp/releases/download/b13678/cudart-llama-bin-win-cuda-13.5-x64.zip', 426314199, 'c2bf4cc202bfbaaa7a0b75f5082457c3811326947bb216059b72839d844e9cba')]
SPEECH = HF + 'OpenVoiceOS-Model-Exports/stt_%s_fastconformer_hybrid_large_pc_onnx/resolve/main/%s'
VOICES = [
    ('italian/voice/model.int8.onnx', SPEECH % ('it', 'model.int8.onnx'), 131387355, '099443e3b2c167199e0d450f8853bffff140d75359faef66fa7893deb61d48dc'),
    ('italian/voice/vocab.txt', SPEECH % ('it', 'vocab.txt'), 4365, '955c3b82d9b031aca2447c367975d54ae1b793994ffe4ac9ecc8afd7ccdf87b2'),
    ('english/voice/model.int8.onnx', SPEECH % ('en', 'model.int8.onnx'), 131652238, '475fe9a9fe25e691d155d98ed9704231bcc654a1877f54d68838c4ff4ff5d464'),
    ('english/voice/vocab.txt', SPEECH % ('en', 'vocab.txt'), 11151, 'a0500aca252edd51016735bc25db853149f40f251464d0de0ff8ef6afdba8d11')]
GEMMA = HF + 'unsloth/gemma-4-31B-it-qat-GGUF/resolve/main/'
MODEL = [
    ('intelligenza/modelli/gguf/mtp-gemma-4-31B-it.gguf', GEMMA + 'mtp-gemma-4-31B-it.gguf', 279955968, '3a5e99fd8d0b23afb1fccd1ee0c9ebd1f571d00399c2dae2292d217feeec0f6b'),
    ('intelligenza/modelli/gguf/gemma-4-31B-it-qat-UD-Q4_K_XL.gguf', GEMMA + 'gemma-4-31B-it-qat-UD-Q4_K_XL.gguf', 17287670048, '00b5a7c497f0c8934033088c10a7fa9a4c015e46ee6d89e9c6890650ba5d0e71')]


def stop(why):
    raise SystemExit('\nSTOPPED: ' + why)


def say(text):
    print('\n== ' + text, flush=True)


def sha256(path):
    h = hashlib.sha256()
    with open(path, 'rb') as f:
        while block := f.read(1 << 22):
            h.update(block)
    return h.hexdigest()


def good(path, size, digest):
    """A .ok note next to big files avoids reading 17 GB at every run."""
    if not os.path.isfile(path) or os.path.getsize(path) != size:
        return False
    note = path + '.ok'
    if size > 1 << 28 and os.path.isfile(note) and open(note).read().strip() == digest:
        return True
    if sha256(path) != digest:
        return False
    if size > 1 << 28:
        with open(note, 'w') as f:
            f.write(digest)
    return True


def fetch(path, url, size, digest):
    name = os.path.basename(path)
    if good(path, size, digest):
        print('already here:', name, flush=True)
        return path
    os.makedirs(os.path.dirname(path), exist_ok=True)
    part = path + '.part'
    if os.path.isfile(part) and os.path.getsize(part) > size:
        os.remove(part)
    print('downloading %s (%s)' % (name, '%.1f GB' % (size / 1e9) if size > 1e9 else '%.0f MB' % max(1, size / 1e6)), flush=True)
    for attempt in range(8):
        if os.path.isfile(part) and os.path.getsize(part) == size:
            break
        subprocess.run(['curl.exe', '-L', '--fail', '-C', '-', '--retry', '5', '--retry-delay', '5', '--connect-timeout', '30', '-o', part, url])
    if not os.path.isfile(part) or os.path.getsize(part) != size:
        stop('%s was not downloaded completely. Check the connection and run this again: it resumes from where it stopped.' % name)
    if sha256(part) != digest:
        os.remove(part)
        stop('%s arrived damaged and was deleted. Run this again.' % name)
    os.replace(part, path)
    return path


def unzip(path, folder, only=None):
    with zipfile.ZipFile(path) as z:
        for n in z.namelist():
            base = os.path.basename(n)
            if base and (only is None or base in only):
                with z.open(n) as a, open(os.path.join(folder, base), 'wb') as b:
                    shutil.copyfileobj(a, b)


def video_memory():
    try:
        out = subprocess.run(['nvidia-smi', '--query-gpu=name,memory.total,driver_version', '--format=csv,noheader,nounits'], capture_output=True, text=True, timeout=20).stdout.strip().splitlines()
        return [(name.strip(), int(mb), int(driver.strip().split('.')[0])) for name, mb, driver in (x.rsplit(',', 2) for x in out)]
    except (OSError, ValueError, IndexError, subprocess.TimeoutExpired):
        return []


def convert(iso, folder, downloads):
    if not os.path.isfile(iso):
        stop('disc image not found: ' + iso)
    if os.path.getsize(iso) != ISO_BYTES:
        print('Note: this image is %d bytes, the expected one is %d. The converter will check it.' % (os.path.getsize(iso), ISO_BYTES))
    setup = fetch(os.path.join(downloads, PORT[0]), *PORT[1:])
    say('Converting your disc with S95Sedan\'s installer (several minutes)')
    report = os.path.join(downloads, 'conversion.json')
    if os.path.exists(report):
        os.remove(report)
    # The converter wants a folder of its own, so it works beside ours and the result is moved here.
    work = os.path.join(folder, 'rio', 'converted')
    shutil.rmtree(work, ignore_errors=True)
    subprocess.run([setup, '--install', '--iso', os.path.abspath(iso), '--destination', work, '--platform', 'windows', '--no-shortcuts', '--no-start-menu', '--report', report])
    result = {}
    if os.path.isfile(report):
        with open(report, encoding='utf-8') as f:
            result = json.load(f)
    if not result.get('success'):
        stop('the disc could not be converted: ' + result.get('error', 'no explanation from the converter'))
    for name in os.listdir(work):
        target = os.path.join(folder, name)
        if not os.path.exists(target):
            os.replace(os.path.join(work, name), target)
    shutil.rmtree(work, ignore_errors=True)


def check(folder, thorough=False):
    rio = os.path.join(folder, 'rio')
    need = ['lifeline.exe', 'onnxruntime.dll', 'data/resources.tsv', 'rio/python/python.exe', 'rio/cervello/servizio.py', 'rio/cervello_en/servizio.py', 'rio/stanze/stanze_attive.json',
            'rio/stanze_en/stanze_attive.json', 'rio/italian/voices.tsv', 'rio/english/voices.tsv', 'rio/intelligenza/motore/modelli.conf', 'rio/intelligenza/motore/llama/b13678/llama-server.exe']
    need += list(RUNTIME_FILES) + ['rio/intelligenza/motore/llama/b13678/' + n for n in RUNTIME_FILES]
    missing = [n for n in need if not os.path.exists(os.path.join(folder, n))]
    for n, _, size, digest in VOICES + MODEL:
        f = os.path.join(rio, n)
        if not os.path.isfile(f) or os.path.getsize(f) != size:
            missing.append('rio/' + n)
        elif thorough and sha256(f) != digest:
            missing.append('rio/' + n + ' (damaged: delete it and its .ok file, then install again)')
    return missing


def main():
    sys.stdout.reconfigure(encoding='utf-8', errors='replace')
    p = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    p.add_argument('--folder', required=True); p.add_argument('--iso'); p.add_argument('--exe'); p.add_argument('--skip-model', action='store_true'); p.add_argument('--check', action='store_true')
    a = p.parse_args()
    folder = os.path.abspath(a.folder); rio = os.path.join(folder, 'rio'); downloads = os.path.join(rio, 'downloads')
    if a.check:
        print('Checking every file, about a minute...', flush=True)
        missing = check(folder, True)
        print('Everything is in place.' if not missing else 'Missing: ' + ', '.join(missing))
        raise SystemExit(bool(missing))

    os.makedirs(downloads, exist_ok=True)
    os.environ['TMP'] = os.environ['TEMP'] = tempfile.tempdir = downloads
    cards = video_memory()
    for name, mb, driver in cards:
        print('Graphics card: %s, %.0f GB, driver %d' % (name, mb / 1024, driver))
        if driver < DRIVER:
            print('WARNING: this NVIDIA driver is too old for Rio. Update it to version %d or newer from nvidia.com.' % DRIVER)
    if not any(mb >= 23000 for _, mb, _ in cards):
        print('WARNING: the language model needs an NVIDIA card with 24 GB of memory. The game itself, subtitles and speech recognition will work; Rio will not answer freely.')
    converted = os.path.isfile(os.path.join(folder, 'data', 'resources.tsv'))
    def left(n, size):   # what a file still needs on disk, counting what an interrupted run already downloaded
        n = os.path.join(rio, n)
        return size - max([os.path.getsize(f) for f in (n, n + '.part') if os.path.isfile(f)] + [0])
    free = shutil.disk_usage(folder).free
    want = (0 if converted else 8e9) + (0 if a.skip_model else sum(max(0, left(n, size)) for n, _, size, _ in MODEL)) + (0 if os.path.isfile(os.path.join(rio, 'intelligenza/motore/llama/b13678/complete.txt')) else 3e9) + 1e9
    if free < want:
        stop('not enough space: %.0f GB free, about %.0f needed.' % (free / 1e9, want / 1e9))
    for n in ('lifeline.exe', 'onnxruntime.dll'):   # a running game keeps its own files locked
        n = os.path.join(folder, n)
        if os.path.isfile(n):
            try:
                os.rename(n, n)
                with open(n, 'r+b'):
                    pass
            except OSError:
                stop('the game is running, or its folder is read-only. Close it and run this again.')

    if not converted:
        if not a.iso:
            stop('there is no converted game in this folder: add --iso with your disc image.')
        if os.path.exists(os.path.join(folder, 'data')):
            stop('%s has an incomplete "data" folder. Delete that folder and run this again.' % folder)
        convert(a.iso, folder, downloads)

    say('Opening the data pack with your disc\'s files')
    for c in ('cervello', 'cervello_en'):
        shutil.copytree(os.path.join(HERE, c), os.path.join(rio, c), dirs_exist_ok=True)
    print(datapack.unpack(os.path.join(HERE, 'rio-data.pack'), os.path.join(folder, 'data'), rio), 'files')

    say('Game program')
    exe, original = os.path.join(folder, 'lifeline.exe'), os.path.join(folder, 'lifeline.original.exe')
    new = os.path.abspath(a.exe) if a.exe else fetch(os.path.join(downloads, GAME[0]), *GAME[1:])
    if os.path.isfile(exe) and not os.path.isfile(original):
        os.replace(exe, original)
    shutil.copyfile(new, exe)
    if not os.path.isfile(os.path.join(folder, 'onnxruntime.dll')):
        unzip(fetch(os.path.join(downloads, ORT[0]), *ORT[1:]), folder, {'onnxruntime.dll'})
    engine = os.path.join(rio, 'intelligenza', 'motore', 'llama', 'b13678')
    os.makedirs(engine, exist_ok=True)
    if not all(os.path.isfile(os.path.join(d, n)) for d in (folder, engine) for n in RUNTIME_FILES):
        runtime = fetch(os.path.join(downloads, RUNTIME[0]), *RUNTIME[1:])
        for d in (folder, engine):
            unzip(runtime, d, set(RUNTIME_FILES))

    say('Speech recognition (English and Italian)')
    for n, *rest in VOICES:
        fetch(os.path.join(rio, n), *rest)

    say('Language model engine (llama.cpp)')
    shutil.copyfile(os.path.join(HERE, 'modelli.conf'), os.path.join(rio, 'intelligenza', 'motore', 'modelli.conf'))
    if not os.path.isfile(os.path.join(engine, 'complete.txt')):
        for n, *rest in LLAMA:
            unzip(fetch(os.path.join(downloads, n), *rest), engine)
        with open(os.path.join(engine, 'complete.txt'), 'w') as f:
            f.write('llama.cpp b13678, CUDA 13.5\n')

    if not a.skip_model:
        say('Language model (Gemma 4 31B, 17 GB: this is the long part)')
        for n, *rest in MODEL:
            fetch(os.path.join(rio, n), *rest)

    settings = os.path.join(folder, 'user', 'config.ini')
    if not os.path.isfile(settings):
        os.makedirs(os.path.dirname(settings), exist_ok=True)
        with open(settings, 'w', encoding='ascii') as f:
            f.write('text_language=english\ncommand_language=english\nvoice_language=english\n')
    missing = check(folder)
    if missing and not (a.skip_model and all('gguf' in m for m in missing)):
        stop('something is missing: ' + ', '.join(missing))
    shutil.rmtree(downloads, ignore_errors=True)
    say('Done. Start ' + exe)
    print('Language: Options > Display > Text Language. Free talk can be turned off with "Free Rio".')
    print('First thing to try: hold T, say "What do you see around you?", then let go. Rio needs up to a minute to get ready after the game starts.')
    print('To remove everything, saves included, delete ' + folder)


if __name__ == '__main__':
    main()
