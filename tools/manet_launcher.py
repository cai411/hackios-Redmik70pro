"""Windows launcher adapter for container-run. Only an explicit boot request touches USB."""
from contextlib import contextmanager, redirect_stdout, redirect_stderr
from dataclasses import asdict, dataclass
from datetime import datetime
from pathlib import Path
import json
import re
import runpy
import shutil
import subprocess
import sys
import traceback
import uuid

TOOLS = Path(__file__).resolve().parent
ROOT = TOOLS.parent
if str(TOOLS) not in sys.path:
    sys.path.insert(0, str(TOOLS))
STARTUP = "fv896"
SIZE = 4675903488
RUNNER = runpy.run_path(str(TOOLS / "container-run.py"))
PREFIX = "var53c37"
ARCHIVED = {"var53c37z18t345-auto", "var53c37z19-auto"}


class SelectionError(ValueError):
    pass


@dataclass(frozen=True)
class Package:
    variant: str
    inputs: str
    image: str
    digest: str
    seconds: int

    def info(self):
        return dict(asdict(self), version=self.variant[len(PREFIX):-5],
                    system=self.inputs[len(PREFIX):], size=SIZE)


def version_key(p):
    return tuple(int(s) if s.isdecimal() else s for s in re.split(r'(\d+)', p.info()['version']))


def catalog(root=ROOT, runner=RUNNER):
    """Query the CLI's own startup allowlist and aliases, including shared APFS builds."""
    packages = []
    for name, (seconds, _) in runner["PROFILES"].items():
        if name in ARCHIVED or not re.fullmatch(PREFIX+r"z[0-9][0-9a-z]*-auto", name):
            continue
        try:
            inputs = runner["input_version"](name, startup=STARTUP)
        except ValueError:
            continue
        if not re.fullmatch(PREFIX+r"z[0-9][0-9a-z]*", inputs):
            continue
        folder = root/"tmp"/inputs
        try:
            digest = (folder/"verified.sha256").read_text(encoding="ascii").strip()
        except (OSError, UnicodeError):
            continue
        if not re.fullmatch(r"[0-9a-f]{64}", digest):
            continue
        image = folder/"system.apfs"
        archived = Path("E:/ios-archive/work")/f"system27-{inputs}.apfs"
        if not image.is_file() and archived.is_file():
            image = archived
        packages.append(Package(name, inputs, str(image), digest, seconds))
    return sorted(packages, key=version_key, reverse=True)


def available(p):
    try:
        return Path(p.image).is_file() and Path(p.image).stat().st_size == SIZE
    except OSError:
        return False


def checked_path(path):
    if not path:
        raise SelectionError("请选择一个系统包。")
    image = Path(path)
    if image.is_dir():
        image = image/"system.apfs"
    elif image.name.lower() == "verified.sha256":
        image = image.with_name("system.apfs")
    if image.suffix.lower() != ".apfs" or not image.is_file():
        raise SelectionError("请选择项目的 system.apfs 或包含它的版本文件夹。")
    if image.stat().st_size != SIZE:
        raise SelectionError("镜像大小不匹配。RAM2c 需要完整的 4,675,903,488 字节 APFS 文件。")
    return image.resolve(strict=True)


def identify(path, packages, emit):
    image = checked_path(path)
    matches = [p for p in packages if Path(p.image).resolve() == image]
    if not matches:
        # Never trust a manifest supplied beside a dropped file. A renamed copy
        # must match a record from the project. run_image verifies again at use.
        emit("phase", index=0, title="正在识别外部镜像", detail="按完整文件的 SHA-256 匹配本机版本。")
        digest = RUNNER["image_digest"](image, lambda n, length: emit("progress", done=n, total=length))
        matches = [p for p in packages if p.digest == digest]
    if not matches:
        raise SelectionError("没有找到匹配的已登记版本。请使用本机项目构建的 RAM2c 系统包。")
    return [dict(p.info(), image=str(image)) for p in matches]


def choose(request, packages):
    package = next((p for p in packages if p.variant == request.get("variant")), None)
    if not package or request.get("digest") != package.digest:
        raise SelectionError("该版本或校验记录已变更，请刷新列表后重新选择。")
    image = checked_path(request.get("image"))
    # Use the exact file the operator picked. The original runner checks
    # its full hash and APFS contents against project inputs before ADB.
    return package, image


@contextmanager
def session_lock(directory):
    import msvcrt
    with (directory/"launcher.lock").open("a+b") as lock:
        lock.seek(0)
        try:
            msvcrt.locking(lock.fileno(), msvcrt.LK_NBLCK, 1)
        except OSError as exc:
            raise SelectionError("另一次启动或校验尚未结束。请等待它完成。") from exc
        try:
            yield
        finally:
            lock.seek(0)
            msvcrt.locking(lock.fileno(), msvcrt.LK_UNLCK, 1)


class Transcript:
    """Forward the existing driver's output, keeping its .out and raw XNU log intact."""
    def __init__(self, stream, emit, boot):
        self.stream = stream
        self.emit = emit
        self.boot = boot
        self.pending = ""
        self.restored = False
        self.capturing = False
        self.phase = -1

    def write(self, text):
        self.pending += text
        while "\n" in self.pending:
            line, self.pending = self.pending.split("\n", 1)
            if line.strip():
                self.line(line.rstrip("\r"))
        return len(text)

    def flush(self):
        if self.pending:
            line, self.pending = self.pending, ""
            self.line(line)
        try:
            self.stream.flush()
        except OSError:
            pass  # A full host log must not prevent recovery.

    def state(self, index, title, detail, **kw):
        self.phase = index
        self.emit("phase", index=index, title=title, detail=detail, **kw)

    def line(self, line):
        try:
            self.stream.write(line+"\n")
            self.stream.flush()
        except OSError:
            pass
        self.emit("line", text=line)
        message = re.sub(r"^\[\d\d:\d\d:\d\d\] ", "", line)
        if re.match(r"^payload-cpu.+\.bin \d+ [a-f0-9]{64}$", message):
            self.state(0, "正在校验系统包", "核对完整镜像、APFS 内容和 RAM2c 引导文件。")
        if not self.boot:
            return
        progress = re.fullmatch(r"RAM image bytes (\d+)/(\d+)", message)
        quiet = re.fullmatch(r"Quiet interval (\d+) seconds", message)
        if line.startswith("-startup-ram2c verified:"):
            self.state(1, "正在检查手机", "核对 USB 授权、机型、原槽和屏幕状态。")
        elif re.search(r"(^|\s)temperature: \d+", message):
            self.state(1, "准备重启到引导模式", "请保持 USB 连接，等待 Fastboot 识别设备。")
        elif "Booting OKAY" in message:
            self.state(1, "临时引导已发送", "正在等待手机上的 RAM2c 菜单，无需按键。")
        elif message.startswith("max-download-size:"):
            self.state(2, "正在发送系统包", "XNU 已发送，正在准备第一个分块。", done=0, total=SIZE)
        elif progress:
            done, total = map(int, progress.groups())
            self.state(2, "系统包已发送" if done == total else "正在发送系统包",
                       "等待菜单确认。" if done == total else "请勿拔线或操作启动菜单。",
                       done=done, total=total)
        elif quiet:
            self.capturing = True
            self.state(3, "已发送 iOS 启动指令", "等待自动测试返回。期间 USB 暂时断开属正常现象。",
                       quiet=int(quiet[1]))
        elif self.capturing and (message.startswith("product: xnuloader") or
                                 message.startswith("Uploading ") or "reappeared" in message):
            self.state(4, "正在取回运行日志", "完成后会自动重启至 Android。")
        elif message.startswith(("Startup failed,", "Recovery attempt failed:")):
            self.state(4, "启动异常，正在检查恢复状态", "请保持连接，等待原槽检查完成。")
        elif "Rebooting OKAY" in message:
            self.state(4, "正在等待 Android", "等待系统完成启动，核对原槽 _a。")
        elif message == "Android restored on _a":
            self.restored = True


def failure(exc, report):
    raw = str(exc)
    if isinstance(exc, SelectionError):
        return raw
    if isinstance(exc, FileNotFoundError):
        return "缺少本地文件，请检查项目目录和磁盘连接。" + str(exc.filename or raw)
    if isinstance(exc, PermissionError):
        return "文件不可读写或正被其他程序使用。请检查文件权限和任务记录。"
    if report.restored:
        return "启动流程未全部完成，已确认 Android 恢复到原槽 _a。请查看记录。"
    if "Expected idle manet" in raw:
        return "请确认 Android 位于 _a 槽并熄屏，或在手机空闲时勾选允许亮屏重启。"
    if "Expected manet in Android" in raw:
        return "目标手机需要处于 Android，已完成启动并授权本机 USB 调试。"
    if "Bootloader not found" in raw:
        return "未识别到唯一的指定 Fastboot 设备。请检查 USB 驱动、连接和手机当前状态。"
    if "Android recovery not verified" in raw:
        return "未能确认 Android 已恢复，请先检查手机状态，不要重复启动。"
    if isinstance(exc, subprocess.SubprocessError) and report.phase == 1:
        return "无法连接指定手机。请确认 Android 已开机并授权本机 USB 调试，检查线缆和驱动。"
    if report.phase == 0:
        return "离线校验未通过，未发送引导。请检查镜像、配套内核与校验记录。"
    return "流程中断，未确认 Android 恢复。请先检查手机和任务记录。"


def perform(package, image, boot, awake, report, token, runner=RUNNER):
    report.state(0, "正在校验配套引导", "检查启动参数、内核和设备树。")
    print(f"版本 {package.variant} · 系统 {package.inputs}\n文件 {image}\nSHA-256 预期值 {package.digest}")
    if boot:
        for tool in (runner['ADB'], runner['driver']['FB']):
            if not tool.is_file():
                raise SelectionError("找不到 Android 平台工具 "+str(tool))
        if shutil.disk_usage(ROOT/"dist").free < 600 << 20:
            raise SelectionError("项目盘剩余空间不足 600 MiB，无法创建临时分块。")
    payload = runner["build"](package.variant)
    suffix = "-L"+token
    runner["run_image"](package.variant, payload, suffix, image, ROOT/"tmp"/package.inputs,
                        startup=STARTUP, verify_only=not boot, allow_awake=awake,
                        hash_progress=lambda n, length: report.emit("progress", done=n, total=length))
    if not boot:
        return "verified", "系统包、内核和 RAM2c 引导校验通过。没有连接手机。"
    raw = ROOT/"dist"/f"xnu-{package.variant}-startup-ram2c-container-t{package.seconds+6}{suffix}.log"
    if not report.restored:
        raise RuntimeError("Android recovery not verified")
    if not raw.is_file() or not raw.stat().st_size:
        return "warning", "已回到 Android 原槽，但未找到本轮 XNU 日志。"
    print("运行日志 "+str(raw))
    data = raw.read_bytes()
    if not (b"manet-startup: XNU iOS 27.2 RAM" in data and
            b"== PANIC: return_panic: the panic that was asked for" in data):
        return "warning", "已回到 Android 原槽。日志缺少启动或定时返回标记，请核对本轮记录。"
    return "complete", "已取回 XNU 日志，Android 已在原槽 _a 启动完成。"


def dispatch(request, emit):
    packages = catalog()
    action = request.get("action")
    if action == "catalog":
        emit("packages", rows=[p.info() for p in packages if available(p)])
        return 0
    if action == "identify":
        emit("packages", rows=identify(request.get("image"), packages, emit))
        return 0
    if action not in ("verify", "boot"):
        raise SelectionError("未知操作。")
    package, image = choose(request, packages)
    directory = ROOT/"dist"/"launcher"
    directory.mkdir(exist_ok=True)
    token = datetime.now().strftime("%Y%m%d-%H%M%S")+"-"+uuid.uuid4().hex[:8]
    log = directory/f"{token}-{package.info()['version']}-{action}.txt"
    boot = action == "boot"
    with session_lock(directory), log.open("x", encoding="utf-8") as handle:
        emit("log", path=str(log))
        report = Transcript(handle, emit, boot)
        with redirect_stdout(report), redirect_stderr(report):
            try:
                status, detail = perform(package, image, boot, request.get("awake") is True, report, token)
            except Exception as exc:
                traceback.print_exc()
                status, detail = "error", failure(exc, report)
            report.flush()
            report.line(detail)
            emit("result", status=status, detail=detail)
            return 1 if status == "error" else 0


def main():
    output = sys.stdout
    def send(event, **kw):
        nonlocal output
        if output is None:
            return
        try:
            print(json.dumps(dict(event=event, **kw), ensure_ascii=True), file=output, flush=True)
        except OSError:
            # The GUI may have exited. Do not interrupt the original driver's
            # waiting, capture or Android recovery if the pipe has gone away.
            output = None
    try:
        return dispatch(json.loads(sys.stdin.buffer.readline().decode("utf-8-sig")), send)
    except Exception as exc:
        send("result", status="error", detail=str(exc) or type(exc).__name__)
        return 1


if __name__ == "__main__":
    sys.exit(main())
