"""Fetches what the live watch face is built with: get_libs.py FOLDER

AndroidX comes from Microsoft's NuGet packages, which carry Google's own unchanged library files, Kotlin from Maven Central,
and R8 (the shrinker) from Microsoft's Android SDK package. Makes FOLDER/libs, FOLDER/jars and FOLDER/sdk for tools/build.sh.
"""
import concurrent.futures as F, io, json, os, re, sys, urllib.request, zipfile

OUT = sys.argv[1]
NUGET, MAVEN = 'https://api.nuget.org/v3-flatcontainer', 'https://repo1.maven.org/maven2'
START = [('xamarin.androidx.wear.watchface', '1.2.1.15')]
KOTLIN = ['org/jetbrains/kotlin/kotlin-stdlib/2.1.21/kotlin-stdlib-2.1.21.jar', 'org/jetbrains/kotlinx/kotlinx-coroutines-core-jvm/1.10.2/kotlinx-coroutines-core-jvm-1.10.2.jar',
          'org/jetbrains/kotlinx/kotlinx-coroutines-android/1.10.2/kotlinx-coroutines-android-1.10.2.jar', 'com/google/guava/listenablefuture/1.0/listenablefuture-1.0.jar', 'org/jspecify/jspecify/1.0.0/jspecify-1.0.0.jar']
SDK = 'microsoft.android.sdk.linux'


def get(url, headers={}):
    for i in range(4):
        try: return urllib.request.urlopen(urllib.request.Request(url, headers=headers), timeout=60).read()
        except OSError as e: error = e
    raise error


def order(v): return [int(x) if x.isdigit() else -1 for x in re.split(r'[.\-+]', v)]


def package(name, wanted):
    """One package: its library files, and what it needs in turn. Takes the lowest version that will do, like NuGet itself."""
    name = name.lower(); have = json.loads(get(f'{NUGET}/{name}/index.json'))['versions']; low = re.match(r'[\[(]?([\d.]+[^,\])]*)', wanted)[1]
    version = low if low in have else sorted((x for x in have if '-' not in x and order(x) >= order(low)), key=order)[0]
    z = zipfile.ZipFile(io.BytesIO(get(f'{NUGET}/{name}/{version}/{name}.{version}.nupkg'))); spec = z.read(next(n for n in z.namelist() if n.endswith('.nuspec'))).decode()
    for n in z.namelist():
        if not n.endswith(('.aar', '.jar')) or '/ref/' in n: continue
        data, base = z.read(n), os.path.basename(n); open(f'{OUT}/libs/{base}', 'wb').write(data)
        if n.endswith('.aar'):
            inner = zipfile.ZipFile(io.BytesIO(data)); data = inner.read('classes.jar') if 'classes.jar' in inner.namelist() else None
        if data: open(f'{OUT}/jars/{base[:-4]}.jar', 'wb').write(data)
    group = re.split('<group', spec)[-1]; return re.findall(r'<dependency id="([^"]+)" version="([^"]+)"', group)


def libraries():
    seen = {n for n, _ in START}
    with F.ThreadPoolExecutor(8) as pool:
        running = {pool.submit(package, *p) for p in START}
        while running:
            done, running = F.wait(running, return_when=F.FIRST_COMPLETED)
            for d in done:
                for name, version in d.result():
                    if name.lower() not in seen and name.lower().startswith('xamarin'): seen.add(name.lower()); running.add(pool.submit(package, name, version))
    for k in KOTLIN: open(f'{OUT}/jars/{os.path.basename(k)}', 'wb').write(get(f'{MAVEN}/{k}'))


class Remote(io.RawIOBase):
    """A file on the web read in pieces, so that one small file can be taken out of a very large package."""
    def __init__(self, url): self.url, self.at = url, 0; self.size = int(urllib.request.urlopen(urllib.request.Request(url, method='HEAD')).headers['Content-Length'])
    def seekable(self): return True
    def readable(self): return True
    def tell(self): return self.at
    def seek(self, o, whence=0): self.at = [0, self.at, self.size][whence] + o; return self.at
    def readinto(self, b):
        end = min(self.at + len(b), self.size) - 1
        if end < self.at: return 0
        d = get(self.url, {'Range': f'bytes={self.at}-{end}'}); b[:len(d)] = d; self.at += len(d); return len(d)


def shrinker():
    version = [v for v in json.loads(get(f'{NUGET}/{SDK}/index.json'))['versions'] if '-' not in v and v.startswith('35.')][-1]
    z = zipfile.ZipFile(io.BufferedReader(Remote(f'{NUGET}/{SDK}/{version}/{SDK}.{version}.nupkg'), 4 << 20)); open(f'{OUT}/sdk/r8.jar', 'wb').write(z.read(next(n for n in z.namelist() if n.endswith('/r8.jar'))))


for d in ('libs', 'jars', 'sdk'): os.makedirs(f'{OUT}/{d}', exist_ok=True)
with F.ThreadPoolExecutor(2) as both:
    for job in [both.submit(libraries), both.submit(shrinker)]: job.result()
print(len(os.listdir(f'{OUT}/jars')), 'libraries and the shrinker are in', OUT)
