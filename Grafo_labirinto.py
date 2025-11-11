import tkinter as tk
from tkinter import messagebox
from collections import deque

# Configuração / Paleta

ROWS = 20
COLS = 30
CELL_SIZE = 28     
PADDING = 2
DELAY_MS = 40      

COLORS = {
    'wall': "#1E3A5F",     # parede
    'path': "#FFFFFF",     # caminho livre
    'start': "#4CAF50",    # início 'S'
    'end': "#F44336",      # fim 'E'
    'frontier': "#AED6F1", # na fila
    'visited': "#D6EAF8",  # visitado
    'final': "#FF0080",    # caminho final (rosa choque)
    'grid_line': "#DDDDDD",
}


# Classe principal

class MazeEditorGUI:
    def __init__(self, root):
        self.root = root
        self.root.title("Solucionador de Labirintos (BFS)")

        self.labirinto = [[' ' for _ in range(COLS)] for _ in range(ROWS)]

        self.grid_cells = {}

        self.inicio_pos = None
        self.fim_pos = None

        self.fila = None
        self.visitados = set()
        self.predecessores = {}
        self.job_after = None
        self.is_searching = False

        self.mode = tk.StringVar(value='edit')

        self.tool_var = tk.StringVar(value='wall')

        self._build_widgets()
        self._draw_grid_initial()

    # Construção da interface

    def _build_widgets(self):
        top_frame = tk.Frame(self.root)
        top_frame.pack(side=tk.TOP, fill=tk.X, padx=6, pady=6)

        # Ferramentas 
        tools_frame = tk.LabelFrame(top_frame, text="Modo Edição - Ferramenta")
        tools_frame.pack(side=tk.LEFT, padx=6)
        tk.Radiobutton(tools_frame, text="Parede (#)", variable=self.tool_var, value='wall').pack(anchor='w')
        tk.Radiobutton(tools_frame, text="Caminho ( )", variable=self.tool_var, value='path').pack(anchor='w')
        tk.Radiobutton(tools_frame, text="Início (S)", variable=self.tool_var, value='S').pack(anchor='w')
        tk.Radiobutton(tools_frame, text="Fim (E)", variable=self.tool_var, value='E').pack(anchor='w')

        # Modo da aplicação
        mode_frame = tk.LabelFrame(top_frame, text="Modo da Aplicação")
        mode_frame.pack(side=tk.LEFT, padx=6)
        tk.Radiobutton(mode_frame, text="Edição", variable=self.mode, value='edit', command=self._on_mode_change).pack(anchor='w')
        tk.Radiobutton(mode_frame, text="Simulação", variable=self.mode, value='simulate', command=self._on_mode_change).pack(anchor='w')

        # Botões
        control_frame = tk.Frame(top_frame)
        control_frame.pack(side=tk.LEFT, padx=10)
        self.btn_start = tk.Button(control_frame, text="Iniciar Busca (BFS)", command=self.iniciar_busca)
        self.btn_start.grid(row=0, column=0, padx=3, pady=3)
        self.btn_reset = tk.Button(control_frame, text="Resetar Busca", command=self.resetar_busca)
        self.btn_reset.grid(row=0, column=1, padx=3, pady=3)
        self.btn_clear = tk.Button(control_frame, text="Limpar Labirinto", command=self.limpar_labirinto)
        self.btn_clear.grid(row=0, column=2, padx=3, pady=3)

        # Status
        self.status_var = tk.StringVar(value="Modo edição. Desenhe paredes, S (início) e E (fim).")
        status_label = tk.Label(self.root, textvariable=self.status_var, anchor='w')
        status_label.pack(side=tk.BOTTOM, fill=tk.X, padx=6, pady=4)

        # Canvas
        canvas_frame = tk.Frame(self.root)
        canvas_frame.pack(padx=6, pady=6)
        canvas_width = COLS * CELL_SIZE + PADDING * 2
        canvas_height = ROWS * CELL_SIZE + PADDING * 2
        self.canvas = tk.Canvas(canvas_frame, width=canvas_width, height=canvas_height, bg='white')
        self.canvas.pack()

        # Bindings de mouse
        self.canvas.bind("<Button-1>", self.on_canvas_click)
        self.canvas.bind("<B1-Motion>", self.on_canvas_drag)

    # Desenha a grade inicial

    def _draw_grid_initial(self):
        for r in range(ROWS):
            for c in range(COLS):
                x1 = c * CELL_SIZE + PADDING
                y1 = r * CELL_SIZE + PADDING
                x2 = x1 + CELL_SIZE - 1
                y2 = y1 + CELL_SIZE - 1
                rect = self.canvas.create_rectangle(x1, y1, x2, y2,
                                                    fill=COLORS['path'],
                                                    outline=COLORS['grid_line'])
                self.grid_cells[(r, c)] = rect

    # Converter coords do canvas para célula

    def _canvas_to_cell(self, x, y):
        c = (x - PADDING) // CELL_SIZE
        r = (y - PADDING) // CELL_SIZE
        if 0 <= r < ROWS and 0 <= c < COLS:
            return int(r), int(c)
        return None

    # Eventos do canvas

    def on_canvas_click(self, event):
        if self.mode.get() != 'edit' or self.is_searching:
            return
        cell = self._canvas_to_cell(event.x, event.y)
        if cell:
            self.editar_celula(cell[0], cell[1], self.tool_var.get())

    def on_canvas_drag(self, event):
        if self.mode.get() != 'edit' or self.is_searching:
            return
        cell = self._canvas_to_cell(event.x, event.y)
        if cell:
            tool = self.tool_var.get()
            if tool in ('S', 'E'):  
                return
            self.editar_celula(cell[0], cell[1], tool)

    # Edita célula (modelo + visual)

    def editar_celula(self, r, c, tool):
        current = self.labirinto[r][c]

        if tool == 'S':
            if self.inicio_pos:
                pr, pc = self.inicio_pos
                self.labirinto[pr][pc] = ' '
                self._color_cell(pr, pc, COLORS['path'])
            self.labirinto[r][c] = 'S'
            self.inicio_pos = (r, c)
            self._color_cell(r, c, COLORS['start'])
            self.status_var.set(f"Início definido em {self.inicio_pos}")
            return

        if tool == 'E':
            if self.fim_pos:
                pr, pc = self.fim_pos
                self.labirinto[pr][pc] = ' '
                self._color_cell(pr, pc, COLORS['path'])
            self.labirinto[r][c] = 'E'
            self.fim_pos = (r, c)
            self._color_cell(r, c, COLORS['end'])
            self.status_var.set(f"Fim definido em {self.fim_pos}")
            return

        # Ferramenta parede
        if tool == 'wall':
            if current == 'S':
                self.inicio_pos = None
            if current == 'E':
                self.fim_pos = None
            self.labirinto[r][c] = '#'
            self._color_cell(r, c, COLORS['wall'])
            return

        # Ferramenta caminho
        if tool == 'path':
            if current == 'S':
                self.inicio_pos = None
            if current == 'E':
                self.fim_pos = None
            self.labirinto[r][c] = ' '
            self._color_cell(r, c, COLORS['path'])
            return

    # Pinta célula no canvas

    def _color_cell(self, r, c, color):
        rect = self.grid_cells[(r, c)]
        self.canvas.itemconfig(rect, fill=color)

    # Alteração de modo

    def _on_mode_change(self):
        mode = self.mode.get()
        if mode == 'edit':
            self.status_var.set("Modo edição ativado.")
            self.btn_start.config(state=tk.NORMAL)
            self.btn_clear.config(state=tk.NORMAL)
        else:
            self.status_var.set("Modo simulação selecionado. Use 'Iniciar Busca (BFS)' para rodar.")

    # Iniciar a busca BFS animada

    def iniciar_busca(self):
        if self.is_searching:
            return
        if not self.inicio_pos or not self.fim_pos:
            messagebox.showwarning("Aviso", "Defina um ponto de Início (S) e um Fim (E) antes de iniciar a busca.")
            return

        self.is_searching = True
        self.mode.set('simulate')
        self.btn_start.config(state=tk.DISABLED)
        self.btn_clear.config(state=tk.DISABLED)

        self._clear_search_colors()
        self.fila = deque()
        self.visitados = set()
        self.predecessores = {}

        sr, sc = self.inicio_pos
        self.fila.append((sr, sc))
        self.visitados.add((sr, sc))
        self._color_cell(sr, sc, COLORS['start'])
        self.status_var.set("Busca iniciada...")
        self.job_after = self.root.after(DELAY_MS, self.processar_passo_bfs)

    # Executa um passo do BFS

    def processar_passo_bfs(self):
        if not self.fila:
            self.status_var.set("Caminho não encontrado.")
            self._finish_search(found=False)
            return

        r, c = self.fila.popleft()

        if (r, c) == self.fim_pos:
            self.status_var.set("Fim encontrado! Reconstruindo caminho...")
            self._reconstruir_caminho((r, c))
            self._finish_search(found=True)
            return

        if (r, c) != self.inicio_pos and (r, c) != self.fim_pos:
            self._color_cell(r, c, COLORS['visited'])

        for dr, dc in [(-1, 0), (1, 0), (0, -1), (0, 1)]:
            nr, nc = r + dr, c + dc
            if 0 <= nr < ROWS and 0 <= nc < COLS:
                if (nr, nc) in self.visitados:
                    continue
                if self.labirinto[nr][nc] == '#':
                    continue
                self.visitados.add((nr, nc))
                self.predecessores[(nr, nc)] = (r, c)
                if (nr, nc) != self.inicio_pos and (nr, nc) != self.fim_pos:
                    self._color_cell(nr, nc, COLORS['frontier'])
                self.fila.append((nr, nc))

        self.job_after = self.root.after(DELAY_MS, self.processar_passo_bfs)

    # Reconstruir caminho

    def _reconstruir_caminho(self, end_pos):
        path = []
        cur = end_pos
        while cur != self.inicio_pos:
            path.append(cur)
            cur = self.predecessores.get(cur)
            if cur is None:
                break
        for (r, c) in reversed(path):
            if (r, c) != self.inicio_pos and (r, c) != self.fim_pos:
                self._color_cell(r, c, COLORS['final'])
        self.status_var.set(f"Caminho reconstruído (tamanho {len(path)}).")

    # Finaliza busca

    def _finish_search(self, found):
        if self.job_after:
            try:
                self.root.after_cancel(self.job_after)
            except Exception:
                pass
            self.job_after = None
        self.is_searching = False
        self.btn_start.config(state=tk.NORMAL)
        self.btn_clear.config(state=tk.NORMAL)

    # Resetar busca

    def resetar_busca(self):
        if self.is_searching and self.job_after:
            try:
                self.root.after_cancel(self.job_after)
            except Exception:
                pass
            self.job_after = None
            self.is_searching = False

        self.fila = None
        self.visitados = set()
        self.predecessores = {}
        for r in range(ROWS):
            for c in range(COLS):
                val = self.labirinto[r][c]
                if val == '#':
                    self._color_cell(r, c, COLORS['wall'])
                elif val == 'S':
                    self._color_cell(r, c, COLORS['start'])
                elif val == 'E':
                    self._color_cell(r, c, COLORS['end'])
                else:
                    self._color_cell(r, c, COLORS['path'])
        self.status_var.set("Resultados da busca resetados.")

    # Limpar labirinto

    def limpar_labirinto(self):
        if self.is_searching:
            messagebox.showinfo("Info", "Pare a busca antes de limpar o labirinto.")
            return
        for r in range(ROWS):
            for c in range(COLS):
                self.labirinto[r][c] = ' '
                self._color_cell(r, c, COLORS['path'])
        self.inicio_pos = None
        self.fim_pos = None
        self.status_var.set("Labirinto limpo.")

    # Limpar cores de busca

    def _clear_search_colors(self):
        for r in range(ROWS):
            for c in range(COLS):
                val = self.labirinto[r][c]
                if val == '#':
                    self._color_cell(r, c, COLORS['wall'])
                elif val == 'S':
                    self._color_cell(r, c, COLORS['start'])
                elif val == 'E':
                    self._color_cell(r, c, COLORS['end'])
                else:
                    self._color_cell(r, c, COLORS['path'])


# Executa aplicação

if __name__ == "__main__":
    root = tk.Tk()
    app = MazeEditorGUI(root)
    root.mainloop()
