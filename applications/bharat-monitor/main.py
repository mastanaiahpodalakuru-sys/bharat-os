"""Bharat System Monitor — Non-blocking /proc, disk, network, process, and systemd inspector."""

from __future__ import annotations

import os
import shutil
import signal
import sys
from pathlib import Path

from bharat_common import run_cmd
from bharat_common.qt_app import launch_qml_app, run_in_worker


def create_backend_class():
    from PyQt6.QtCore import QObject, QTimer, pyqtProperty, pyqtSignal, pyqtSlot

    class MonitorBackend(QObject):
        metricsUpdated = pyqtSignal()

        def __init__(self, defer_probe: bool = True) -> None:
            super().__init__()
            self._prev_cpu: tuple[int, int] | None = None
            self._prev_net: tuple[int, int] | None = None
            self._cpu_pct = "0.0%"
            self._mem_text = "Loading..."
            self._disk_text = "Loading..."
            self._net_text = "Rx 0 KB/s · Tx 0 KB/s"
            self._processes_text = "Loading processes..."
            self._services_text = "Loading systemd units..."
            self._refreshing = False

            self._timer = QTimer(self)
            self._timer.setInterval(2000)
            self._timer.timeout.connect(self.refresh)
            if defer_probe:
                QTimer.singleShot(0, self.refresh)
                self._timer.start()

        @pyqtProperty(str, notify=metricsUpdated)
        def cpuPercent(self) -> str:
            return self._cpu_pct

        @pyqtProperty(str, notify=metricsUpdated)
        def memoryText(self) -> str:
            return self._mem_text

        @pyqtProperty(str, notify=metricsUpdated)
        def diskText(self) -> str:
            return self._disk_text

        @pyqtProperty(str, notify=metricsUpdated)
        def networkText(self) -> str:
            return self._net_text

        @pyqtProperty(str, notify=metricsUpdated)
        def processesText(self) -> str:
            return self._processes_text

        @pyqtProperty(str, notify=metricsUpdated)
        def servicesText(self) -> str:
            return self._services_text

        def _read_cpu(self) -> str:
            stat = Path("/proc/stat")
            if not stat.is_file():
                return "N/A"
            first = stat.read_text(encoding="utf-8").splitlines()[0].split()
            vals = [int(x) for x in first[1:]]
            idle = vals[3] + (vals[4] if len(vals) > 4 else 0)
            total = sum(vals)
            if self._prev_cpu is None:
                self._prev_cpu = (idle, total)
                return "0.0%"
            prev_idle, prev_total = self._prev_cpu
            self._prev_cpu = (idle, total)
            d_total = total - prev_total
            d_idle = idle - prev_idle
            if d_total <= 0:
                return "0.0%"
            pct = 100.0 * (d_total - d_idle) / d_total
            return f"{pct:.1f}%"

        def _read_mem(self) -> str:
            meminfo = Path("/proc/meminfo")
            if not meminfo.is_file():
                return "N/A"
            data: dict[str, int] = {}
            for line in meminfo.read_text(encoding="utf-8").splitlines():
                parts = line.split()
                if len(parts) >= 2:
                    data[parts[0].rstrip(":")] = int(parts[1])
            total_gb = data.get("MemTotal", 0) / (1024 * 1024)
            avail_gb = data.get("MemAvailable", 0) / (1024 * 1024)
            used_gb = max(0.0, total_gb - avail_gb)
            return f"{used_gb:.1f} / {total_gb:.1f} GB"

        def _read_net(self) -> str:
            netdev = Path("/proc/net/dev")
            if not netdev.is_file():
                return "N/A"
            rx_total = 0
            tx_total = 0
            for line in netdev.read_text(encoding="utf-8").splitlines()[2:]:
                if ":" not in line:
                    continue
                iface, rest = line.split(":", 1)
                if iface.strip() == "lo":
                    continue
                cols = rest.split()
                if len(cols) >= 9:
                    rx_total += int(cols[0])
                    tx_total += int(cols[8])
            if self._prev_net is None:
                self._prev_net = (rx_total, tx_total)
                return "Rx 0 KB/s · Tx 0 KB/s"
            prx, ptx = self._prev_net
            self._prev_net = (rx_total, tx_total)
            rx_kbs = max(0.0, (rx_total - prx) / 1024.0 / 2.0)
            tx_kbs = max(0.0, (tx_total - ptx) / 1024.0 / 2.0)
            return f"Rx {rx_kbs:.1f} KB/s · Tx {tx_kbs:.1f} KB/s"

        @pyqtSlot()
        def refresh(self) -> None:
            if self._refreshing:
                return
            self._refreshing = True

            def work() -> tuple[str, str, str, str, str, str]:
                cpu_pct = self._read_cpu()
                mem_text = self._read_mem()
                net_text = self._read_net()

                usage = shutil.disk_usage("/")
                used_gb = (usage.total - usage.free) / (1024 ** 3)
                tot_gb = usage.total / (1024 ** 3)
                disk_text = f"{used_gb:.1f} / {tot_gb:.1f} GB"

                ps = run_cmd(["ps", "-eo", "pid,user,pcpu,pmem,comm", "--sort=-pcpu"])
                processes_text = "\n".join(ps.stdout.splitlines()[:25]) if ps.ok else (ps.stderr or "ps unavailable")

                svc = run_cmd(["systemctl", "list-units", "--type=service", "--state=running", "--no-pager", "--plain"])
                services_text = "\n".join(svc.stdout.splitlines()[:25]) if svc.ok else (svc.stderr or "systemctl unavailable")
                return cpu_pct, mem_text, net_text, disk_text, processes_text, services_text

            def done(res: tuple[str, str, str, str, str, str]) -> None:
                (
                    self._cpu_pct,
                    self._mem_text,
                    self._net_text,
                    self._disk_text,
                    self._processes_text,
                    self._services_text,
                ) = res
                self._refreshing = False
                self.metricsUpdated.emit()

            def fail(_err: str) -> None:
                self._refreshing = False

            run_in_worker(self, work, done, fail)

        @pyqtSlot(int, result=str)
        def terminateProcess(self, pid: int) -> str:
            if pid <= 1:
                return "Refused: cannot terminate PID <= 1"
            try:
                os.kill(pid, signal.SIGTERM)
                self.refresh()
                return f"Sent SIGTERM to PID {pid}"
            except PermissionError:
                return f"Permission denied for PID {pid}"
            except ProcessLookupError:
                return f"Process {pid} no longer exists"

    return MonitorBackend


def main() -> int:
    MonitorBackend = create_backend_class()
    backend = MonitorBackend()
    return launch_qml_app(
        app_id="bharat-monitor",
        app_name="Bharat System Monitor",
        qml_file=Path(__file__).parent / "ui.qml",
        context_objects={"monitorBackend": backend},
    )


if __name__ == "__main__":
    sys.exit(main())
