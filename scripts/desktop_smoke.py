"""Exercise the actual desktop GUI on a host with a working Tk display.

Uses a fresh fictional workspace, predictable file chooser selections, and
keyboard shortcuts on the real buttons. No user files, network, or settings are touched.
Run: PYTHONPATH=src python scripts/desktop_smoke.py
"""
from pathlib import Path
import json
import shutil
import tempfile
import time
import tkinter as tk
from tkinter import ttk, filedialog, messagebox
from unittest.mock import patch
from ing.desktop import launch

HERE = Path(__file__).resolve().parents[1]
with tempfile.TemporaryDirectory(prefix="ing-ui-smoke-") as temp:
    root = Path(temp)
    work = root / "My files – 数据"
    shutil.copytree(HERE/"examples"/"report", work)
    before = {p.name:p.read_bytes() for p in work.iterdir() if p.is_file()}
    baseline=root/"baseline.json"
    html=root/"review.html"
    report=root/"review.json"
    paths=iter([str(work/"original.ing"), str(work/"changed.ing"), str(baseline)])
    saves=iter([str(baseline),str(html),str(report)])
    real_tk=tk.Tk
    results=[]
    errors=[]

    def factory(*args,**kwargs):
        window=real_tk(*args,**kwargs)
        deadline=time.monotonic()+30
        def widgets(w):
            for child in w.winfo_children():
                yield child
                yield from widgets(child)
        def shortcut(key):
            label = f"(Ctrl+{key.upper()})"
            buttons = [w for w in widgets(window) if isinstance(w,ttk.Button) and str(w.cget("text")).endswith(label)]
            assert len(buttons) == 1, f"Expected one button showing {label}"
            button = buttons[0]
            disabled = button.instate(["disabled"])
            window.event_generate(f"<Control-KeyPress-{key}>")
            if not disabled:
                assert window.focus_lastfor() == button, f"Focus did not follow {label}"
        def result_rows():
            table=next(w for w in widgets(window) if isinstance(w,ttk.Treeview))
            return [tuple(table.item(k,"values")) for k in table.get_children()]
        def guarded(action):
            try: action()
            except BaseException as exc:
                errors.append(str(exc));window.destroy()
        def wait_rows(expect,action):
            def poll():
                got=result_rows()
                counts={k:sum(r[1]==k for r in got) for k in expect}
                if counts==expect and len(got)==sum(expect.values()):
                    guarded(action)
                elif time.monotonic()>deadline:
                    errors.append(f"Expected {expect}; got {got}");window.destroy()
                else: window.after(60,poll)
            window.after(60,poll)
        def finish():
            shortcut("e")
            shortcut("s")
            assert html.exists() and "Dependency map" in html.read_text(encoding="utf-8")
            assert json.loads(report.read_text(encoding="utf-8"))["counts"]=={"reuse":2,"redo":2,"review":0}
            assert {p.name:p.read_bytes() for p in work.iterdir() if p.is_file()}==before
            results.append("PASS")
            window.destroy()
        def compare():
            shortcut("e")  # HTML is disabled for snapshots.
            shortcut("s")
            assert baseline.is_file()
            shortcut("o")
            shortcut("b")
            shortcut("3")
            wait_rows({"Reuse":2,"Redo":2},finish)
        def capture():
            shortcut("2")
            wait_rows({"Verified":4},compare)
        def validate():
            window.focus_force()
            window.update()
            shortcut("s")  # Saving is disabled until there is a result.
            shortcut("o")
            shortcut("d")
            shortcut("1")
            shortcut("o")  # Cannot change the selection while validating.
            wait_rows({"Defined":4},capture)
        window.report_callback_exception=lambda exc,value,tb:errors.append(str(value))
        window.after(100, lambda:guarded(validate))
        window.after(35000, lambda:(errors.append("UI timeout"),window.destroy()))
        return window

    def fail_popup(title,message,**kwargs): raise AssertionError(f"{title}: {message}")
    with patch.object(tk,"Tk",factory),patch.object(filedialog,"askopenfilename",side_effect=lambda **kw:next(paths)),patch.object(filedialog,"askdirectory",return_value=str(work)) as folder,patch.object(filedialog,"asksaveasfilename",side_effect=lambda **kw:next(saves)),patch.object(messagebox,"showerror",side_effect=fail_popup):
        launch()
    assert not errors,errors
    folder.assert_called_once()
    assert results==["PASS"],results
print("PASS — actual desktop widgets and local capture / compare / exports")
