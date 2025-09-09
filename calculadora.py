import tkinter as tk
from tkinter import ttk
import ast
import operator as op

# ----------------------
# Avaliador seguro (sem eval)
# ----------------------

ALLOWED_BIN_OPS = {
    ast.Add: op.add,
    ast.Sub: op.sub,
    ast.Mult: op.mul,
    ast.Div: op.truediv,
    ast.FloorDiv: op.floordiv,
    ast.Mod: op.mod,
    ast.Pow: op.pow,
}
ALLOWED_UNARY_OPS = {ast.UAdd: op.pos, ast.USub: op.neg}


def safe_eval(expr: str):
    """Avalia uma expressão matemática simples de forma segura usando AST.
    Suporta: +, -, *, /, //, %, **, parênteses e números decimais.
    """
    try:
        # Substitui vírgula por ponto para decimais (conveniência para pt-BR)
        expr = expr.replace(",", ".")
        node = ast.parse(expr, mode="eval")
        return _eval_node(node.body)
    except ZeroDivisionError:
        raise ZeroDivisionError("Divisão por zero")
    except Exception:
        raise ValueError("Expressão inválida")


def _eval_node(node):
    if isinstance(node, ast.BinOp) and type(node.op) in ALLOWED_BIN_OPS:
        left = _eval_node(node.left)
        right = _eval_node(node.right)
        return ALLOWED_BIN_OPS[type(node.op)](left, right)
    elif isinstance(node, ast.UnaryOp) and type(node.op) in ALLOWED_UNARY_OPS:
        operand = _eval_node(node.operand)
        return ALLOWED_UNARY_OPS[type(node.op)](operand)
    elif isinstance(node, ast.Num):  # Python <3.8
        return node.n
    elif isinstance(node, ast.Constant) and isinstance(node.value, (int, float)):
        return node.value
    elif isinstance(node, ast.Expr):
        return _eval_node(node.value)
    elif isinstance(node, ast.Paren):  # não existe, mas mantido por clareza
        return _eval_node(node.value)
    else:
        raise ValueError("Token não permitido")


# ----------------------
# Aplicativo Tkinter
# ----------------------

class CalculatorApp(ttk.Frame):
    def __init__(self, master):
        super().__init__(master)
        self.master = master
        self.master.title("Calculadora")
        self.master.minsize(320, 420)
        self._configure_style()
        self.pack(fill="both", expand=True)

        self.expression = tk.StringVar()
        self.history = tk.StringVar(value="")

        self._build_ui()
        self._bind_keys()

    def _configure_style(self):
        style = ttk.Style()
        try:
            style.theme_use("clam")
        except Exception:
            pass
        style.configure("Display.TEntry", padding=8, font=("Segoe UI", 18))
        style.configure("History.TLabel", foreground="#666", font=("Segoe UI", 10))
        style.configure("Calc.TButton", padding=10, font=("Segoe UI", 12))
        style.map("Calc.TButton", focuscolor=[("!focus", "#000")])

    def _build_ui(self):
        # Frame do display
        top = ttk.Frame(self)
        top.pack(fill="x", padx=12, pady=12)

        lbl_hist = ttk.Label(top, textvariable=self.history, style="History.TLabel", anchor="e")
        lbl_hist.pack(fill="x")

        self.entry = ttk.Entry(top, textvariable=self.expression, justify="right", style="Display.TEntry")
        self.entry.pack(fill="x", pady=(4, 0))
        self.entry.focus_set()

        # Botões
        btns = [
            ["CE", "C", "⌫", "/"],
            ["7", "8", "9", "*"],
            ["4", "5", "6", "-"],
            ["1", "2", "3", "+"],
            ["(", ")", "0", "."],
            ["±", "//", "%", "="]
        ]

        grid = ttk.Frame(self)
        grid.pack(fill="both", expand=True, padx=12, pady=12)
        grid.columnconfigure((0, 1, 2, 3), weight=1, uniform="col")

        for r, row in enumerate(btns):
            grid.rowconfigure(r, weight=1, uniform="row")
            for c, label in enumerate(row):
                action = (lambda ch=label: self._on_button(ch))
                btn = ttk.Button(grid, text=label, style="Calc.TButton", command=action)
                btn.grid(row=r, column=c, sticky="nsew", padx=4, pady=4)

    def _bind_keys(self):
        for key in "0123456789+-*/%().":
            self.master.bind(key, self._on_key)
        # Divide inteira e potência via atalhos
        self.master.bind("<Control-slash>", lambda e: self._insert("//"))
        self.master.bind("<asciicircum>", lambda e: self._insert("**"))  # ^ -> **

        self.master.bind("<Return>", self._on_enter)
        self.master.bind("=", self._on_enter)
        self.master.bind("<KP_Enter>", self._on_enter)
        self.master.bind("<Escape>", lambda e: self._clear_all())
        self.master.bind("<BackSpace>", lambda e: self._backspace())
        self.master.bind("<Delete>", lambda e: self._clear_entry())

        # Copiar/colar
        self.master.bind("<Control-c>", lambda e: self._copy())
        self.master.bind("<Control-v>", lambda e: self._paste())

    # -------- Handlers --------
    def _on_button(self, label: str):
        if label == "=":
            self._evaluate()
        elif label == "C":
            self._clear_entry()
        elif label == "CE":
            self._clear_all()
        elif label == "⌫":
            self._backspace()
        elif label == "±":
            self._toggle_sign()
        else:
            self._insert(label)

    def _on_key(self, event):
        self._insert(event.char)

    def _on_enter(self, event=None):
        self._evaluate()

    def _insert(self, text: str):
        self.entry.insert(tk.END, text)

    def _clear_entry(self):
        self.expression.set("")

    def _clear_all(self):
        self.history.set("")
        self.expression.set("")

    def _backspace(self):
        cur = self.expression.get()
        if cur:
            self.expression.set(cur[:-1])

    def _toggle_sign(self):
        cur = self.expression.get().strip()
        if not cur:
            self.expression.set("-")
            return
        # Tenta inverter o sinal do último número
        i = len(cur) - 1
        while i >= 0 and (cur[i].isdigit() or cur[i] == "."):
            i -= 1
        # i agora está no índice do último não número
        last_num = cur[i + 1:]
        if not last_num:
            self.expression.set(cur + "-")
            return
        if last_num.startswith("-"):
            last_num = last_num[1:]
        else:
            last_num = "-" + last_num
        self.expression.set(cur[: i + 1] + last_num)

    def _copy(self):
        try:
            text = self.entry.selection_get()
        except Exception:
            text = self.expression.get()
        self.master.clipboard_clear()
        self.master.clipboard_append(text)

    def _paste(self):
        try:
            text = self.master.clipboard_get()
            # apenas caracteres válidos
            allowed = "0123456789+-*/%()., "
            text = "".join(ch for ch in text if ch in allowed)
            self._insert(text)
        except Exception:
            pass

    def _evaluate(self):
        expr = self.expression.get().strip()
        if not expr:
            return
        try:
            result = safe_eval(expr)
            # Normaliza: inteiros sem .0
            if isinstance(result, float) and result.is_integer():
                result = int(result)
            self.history.set(expr + " =")
            self.expression.set(str(result))
        except ZeroDivisionError as e:
            self.history.set(expr)
            self.expression.set("Erro: divisão por zero")
        except Exception:
            self.history.set(expr)
            self.expression.set("Erro: expressão inválida")


def main():
    root = tk.Tk()
    app = CalculatorApp(root)
    root.rowconfigure(0, weight=1)
    root.columnconfigure(0, weight=1)
    app.grid(sticky="nsew")
    root.mainloop()


if __name__ == "__main__":
    main()