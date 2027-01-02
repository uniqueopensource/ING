"""Optional Tk desktop UI; imports Tk only when the user opens it."""
from __future__ import annotations

import queue
import threading
from pathlib import Path
from .model import IngError
from .workspace_ui import calculate, rows, serialize_result

def launch(manifest: str | None = None) -> int:
    try:
        import tkinter as tk
        from tkinter import ttk, filedialog, messagebox
    except ImportError as exc:
        raise IngError("The optional desktop interface requires Tkinter. The CLI works without it.") from exc
    try:
        window = tk.Tk()
    except tk.TclError as exc:
        raise IngError("The desktop interface could not open a display. Use the CLI or a host with Tk support.") from exc

    from .cli import emit

    window.title("ING — Work review")
    window.geometry("970x690")
    window.minsize(790,550)
    window.configure(bg="#f1f3f5")
    style=ttk.Style(window)
    style.configure("Heading.TLabel",font=("TkDefaultFont",12,"bold"))
    style.configure("Treeview",rowheight=27)
    style.configure("Treeview.Heading",font=("TkDefaultFont",10,"bold"))
    # Theme-independent high contrast header.
    banner=tk.Frame(window,bg="#181818")
    banner.pack(fill="x")
    tk.Label(banner,text="ING",font=("TkDefaultFont",23,"bold"),fg="white",bg="#181818").pack(side="left",padx=(22,12),pady=14)
    tk.Label(banner,text="Work review  ·  local and offline",font=("TkDefaultFont",12),fg="#ededed",bg="#181818").pack(side="left",pady=18)
    body=ttk.Frame(window,padding=18)
    body.pack(fill="both",expand=True)
    ttk.Label(body,text="1    Choose your project",style="Heading.TLabel").grid(row=0,column=0,columnspan=3,sticky="w",pady=(0,9))
    body.columnconfigure(1,weight=1)
    m=tk.StringVar(value=manifest or "")
    data=tk.StringVar(value=str(Path(manifest).absolute().parent) if manifest else "")
    base=tk.StringVar()
    status=tk.StringVar(value="Choose a manifest to begin. ING only reads your selected workspace.")
    summary=tk.StringVar(value="No results yet")
    current=None
    pending=False
    messages=queue.Queue()
    controls=[]

    def invalidate(*_):
        nonlocal current
        if pending: return
        current=None
        summary.set("Selection updated. Run a check to refresh.")
        table.delete(*table.get_children())
        save.configure(state="disabled")
        html.configure(state="disabled")

    def select_manifest():
        selected=filedialog.askopenfilename(parent=window,title="Choose an ING manifest",filetypes=[("ING manifest","*.ing"),("JSON","*.json"),("All files","*")])
        if selected:
            m.set(selected)
            data.set(str(Path(selected).parent))
    def select_root():
        selected=filedialog.askdirectory(parent=window,title="Choose workspace folder")
        if selected: data.set(selected)
    def select_baseline():
        selected=filedialog.askopenfilename(parent=window,title="Choose saved baseline",filetypes=[("ING snapshot","*.json"),("All files","*")])
        if selected: base.set(selected)

    def shortcut_button(parent,label,key,command,**options):
        # A separate ring stays visible even on native themes that ignore button colors.
        background=style.lookup("TFrame","background") or window.cget("bg")
        ring=tk.Frame(parent,background=background,padx=2,pady=2)
        button=ttk.Button(ring,text=f"{label} (Ctrl+{key.upper()})",command=command,**options)
        button.pack(fill="x")
        button.bind("<FocusIn>",lambda _:ring.configure(background="#005fcc"))
        button.bind("<FocusOut>",lambda _:ring.configure(background=background))
        def invoke(_):
            if not button.instate(["disabled"]):
                button.focus_set()
                button.invoke()
            return "break"
        window.bind(f"<Control-KeyPress-{key}>",invoke)
        return ring,button

    for row,label,var,action,key in [(1,"Manifest",m,select_manifest,"o"),(2,"Data folder",data,select_root,"d"),(3,"Saved baseline",base,select_baseline,"b")]:
        ttk.Label(body,text=label).grid(row=row,column=0,sticky="w",pady=4,padx=(0,12))
        entry=ttk.Entry(body,textvariable=var,state="readonly")
        entry.grid(row=row,column=1,sticky="ew",pady=4)
        ring,button=shortcut_button(body,"Browse…",key,action)
        ring.grid(row=row,column=2,padx=(10,0),pady=2,sticky="ew")
        controls.append(button)
    controls[0].focus_set()
    ttk.Label(body,text="2    Check the work",style="Heading.TLabel").grid(row=4,column=0,columnspan=3,sticky="w",pady=(15,5))
    actions=ttk.Frame(body);actions.grid(row=5,column=0,columnspan=3,sticky="ew")
    def start(action):
        nonlocal pending,current
        if pending: return
        pending=True;current=None
        selection=(action,m.get(),data.get() or None,base.get() or None)
        summary.set("Checking local evidence…")
        status.set("Working only with the files you selected.")
        table.delete(*table.get_children())
        for obj in controls: obj.configure(state="disabled")
        save.configure(state="disabled");html.configure(state="disabled")
        def work():
            try: messages.put((True,calculate(*selection)))
            except (IngError,OSError,ValueError,RecursionError) as exc: messages.put((False,str(exc)))
            except Exception: messages.put((False,"The check could not complete. Use CLI diagnostics to investigate."))
        threading.Thread(target=work,daemon=True).start()
        window.after(60, poll)
    def poll():
        nonlocal pending,current
        try: ok,value=messages.get_nowait()
        except queue.Empty:
            window.after(60,poll);return
        pending=False
        for button in controls: button.configure(state="normal")
        if not ok:
            summary.set("Could not complete the check")
            status.set(value);return
        current=value
        summary.set(value["message"])
        for row in rows(value):
            table.insert("", "end", values=row, tags=(row[1],))
        save.configure(state="normal" if value["kind"] in {"snapshot","plan"} else "disabled")
        html.configure(state="normal" if value["kind"]=="plan" else "disabled")
        status.set("Review the result, then save a new file if needed. Original files are unchanged.")
    for label,action,key in [("Validate manifest","validate","1"),("Capture baseline","capture","2"),("Compare changes","compare","3")]:
        ring,button=shortcut_button(actions,label,key,lambda a=action:start(a))
        ring.pack(side="left",padx=(0,9));controls.append(button)
    ttk.Label(body,text="3    Review results",style="Heading.TLabel").grid(row=6,column=0,columnspan=3,sticky="w",pady=(16,5))
    ttk.Label(body,textvariable=summary,style="Heading.TLabel",wraplength=825).grid(row=7,column=0,columnspan=3,sticky="w",pady=(1,7))
    panel=ttk.Frame(body);panel.grid(row=8,column=0,columnspan=3,sticky="nsew");body.rowconfigure(8,weight=1)
    panel.columnconfigure(0,weight=1);panel.rowconfigure(0,weight=1)
    table=ttk.Treeview(panel,columns=("task","status","reason"),show="headings",selectmode="browse")
    table.heading("task",text="Task");table.heading("status",text="Result");table.heading("reason",text="Evidence / reason")
    table.column("task",width=145,minwidth=95,stretch=True);table.column("status",width=110,minwidth=85,stretch=False);table.column("reason",width=565,minwidth=240,stretch=True)
    table.tag_configure("Reuse",foreground="#155e43");table.tag_configure("Verified",foreground="#155e43")
    table.tag_configure("Redo",foreground="#9a470e");table.tag_configure("Review",foreground="#9b223c")
    table.grid(row=0,column=0,sticky="nsew")
    sy=ttk.Scrollbar(panel,orient="vertical",command=table.yview);sy.grid(row=0,column=1,sticky="ns");table.configure(yscrollcommand=sy.set)
    sx=ttk.Scrollbar(panel,orient="horizontal",command=table.xview);sx.grid(row=1,column=0,sticky="ew");table.configure(xscrollcommand=sx.set)
    output=ttk.Frame(body);output.grid(row=9,column=0,columnspan=3,sticky="ew",pady=(10,0))
    portable=tk.BooleanVar(value=False)
    def export(fmt):
        if current is None or pending: return
        suffix=".html" if fmt=="html" else ".json"
        selected=filedialog.asksaveasfilename(parent=window,title="Save a new result file",defaultextension=suffix,initialfile=("baseline.json" if current["kind"]=="snapshot" else "review"+suffix),filetypes=[("ING result","*"+suffix)])
        if not selected: return
        try:
            emit(serialize_result(current,fmt),selected,portable.get())
        except (IngError,OSError,ValueError) as exc:
            messagebox.showerror("Could not save",str(exc),parent=window);return
        status.set("Saved a new file. No existing file was replaced.")
    ring,save=shortcut_button(output,"Save JSON","s",lambda:export("json"),state="disabled")
    ring.pack(side="left")
    ring,html=shortcut_button(output,"Save HTML report","e",lambda:export("html"),state="disabled")
    ring.pack(side="left",padx=8)
    ttk.Checkbutton(output,text="Portable output (USB drives)",variable=portable).pack(side="right")
    ttk.Label(body,textvariable=status,wraplength=825).grid(row=10,column=0,columnspan=3,sticky="ew",pady=(12,0))
    # Existing results must never be reused after a selection change.
    for var in (m,data,base):var.trace_add("write",invalidate)
    window.mainloop()
    return 0
