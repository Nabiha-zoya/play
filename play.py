import pygame
import sys
import random
import math
import copy

# --- CONFIGURATION ---
ROWS, COLS = 9, 6
CELL_SIZE = 75
MARGIN = 20
HEADER_HEIGHT = 80
WIDTH = COLS * CELL_SIZE + MARGIN * 2
HEIGHT = ROWS * CELL_SIZE + HEADER_HEIGHT + MARGIN
FPS = 60

# Colors
BG_COLOR = (18, 18, 24)
GRID_COLOR = (45, 48, 62)
TEXT_COLOR = (240, 240, 245)
PLAYER_COLORS = {
    1: (255, 65, 85),   # Human (Red/Coral)
    2: (50, 205, 110)   # Computer AI (Neon Green)
}
PLAYER_NAMES = {1: "YOU (Red)", 2: "COMPUTER (Green)"}

# Initialize Pygame
pygame.init()
screen = pygame.display.set_mode((WIDTH, HEIGHT))
pygame.display.set_caption("Chain Reaction - Player vs AI")
clock = pygame.time.Clock()
font_large = pygame.font.SysFont("segoeui", 26, bold=True)
font_small = pygame.font.SysFont("segoeui", 16)


class Cell:
    def __init__(self, r, c):
        self.r = r
        self.c = c
        self.owner = 0  # 0 = empty, 1 = Human, 2 = AI
        self.count = 0
        self.critical_mass = self._calc_critical_mass()

    def _calc_critical_mass(self):
        neighbors = 4
        if self.r in (0, ROWS - 1):
            neighbors -= 1
        if self.c in (0, COLS - 1):
            neighbors -= 1
        return neighbors


class ChainReactionGame:
    def __init__(self):
        self.reset()

    def reset(self):
        self.grid = [[Cell(r, c) for c in range(COLS)] for r in range(ROWS)]
        self.turn = 1  # 1 = Human, 2 = AI
        self.moves_made = {1: 0, 2: 0}
        self.game_over = False
        self.winner = None
        self.explosion_queue = []
        self.animating = False
        self.anim_timer = 0
        self.particles = []

    def get_neighbors(self, r, c):
        neighbors = []
        for dr, dc in [(-1, 0), (1, 0), (0, -1), (0, 1)]:
            nr, nc = r + dr, c + dc
            if 0 <= nr < ROWS and 0 <= nc < COLS:
                neighbors.append((nr, nc))
        return neighbors

    def is_valid_move(self, r, c, player):
        cell = self.grid[r][c]
        return cell.owner == 0 or cell.owner == player

    def place_orb(self, r, c, player):
        if not self.is_valid_move(r, c, player):
            return False

        cell = self.grid[r][c]
        cell.owner = player
        cell.count += 1
        self.moves_made[player] += 1

        if cell.count >= cell.critical_mass:
            self.explosion_queue.append((r, c, player))
            self.animating = True
            self.anim_timer = 12  # Frames per explosion wave
        else:
            self.end_turn()
        return True

    def process_explosions(self):
        if not self.explosion_queue:
            self.animating = False
            self.end_turn()
            return

        # Process one wave of explosions at a time for visual clarity
        current_wave = list(self.explosion_queue)
        self.explosion_queue.clear()

        for r, c, player in current_wave:
            cell = self.grid[r][c]
            if cell.count < cell.critical_mass:
                continue

            cell.count -= cell.critical_mass
            if cell.count == 0:
                cell.owner = 0

            # Spawn explosion particles
            self.spawn_particles(r, c, PLAYER_COLORS[player])

            for nr, nc in self.get_neighbors(r, c):
                ncell = self.grid[nr][nc]
                ncell.owner = player
                ncell.count += 1
                if ncell.count >= ncell.critical_mass and (nr, nc, player) not in self.explosion_queue:
                    self.explosion_queue.append((nr, nc, player))

        if self.check_winner():
            self.explosion_queue.clear()
            self.animating = False
        elif self.explosion_queue:
            self.anim_timer = 12
        else:
            self.animating = False
            self.end_turn()

    def check_winner(self):
        # Can only win after both players have made at least one move
        if self.moves_made[1] == 0 or self.moves_made[2] == 0:
            return False

        counts = {1: 0, 2: 0}
        for r in range(ROWS):
            for c in range(COLS):
                owner = self.grid[r][c].owner
                if owner in counts:
                    counts[owner] += self.grid[r][c].count

        if counts[1] == 0:
            self.game_over = True
            self.winner = 2
            return True
        elif counts[2] == 0:
            self.game_over = True
            self.winner = 1
            return True
        return False

    def end_turn(self):
        if not self.check_winner():
            self.turn = 2 if self.turn == 1 else 1

    # --- SMART AI LOGIC ---
    def ai_move(self):
        valid_moves = [
            (r, c) for r in range(ROWS) for c in range(COLS)
            if self.is_valid_move(r, c, 2)
        ]
        if not valid_moves:
            return

        best_score = -999999
        best_moves = []

        for r, c in valid_moves:
            score = self.evaluate_move(r, c)
            if score > best_score:
                best_score = score
                best_moves = [(r, c)]
            elif score == best_score:
                best_moves.append((r, c))

        chosen_r, chosen_c = random.choice(best_moves)
        self.place_orb(chosen_r, chosen_c, 2)

    def evaluate_move(self, r, c):
        # Simulate move on a lightweight copy of the board
        sim_owner = [[self.grid[i][j].owner for j in range(COLS)] for i in range(ROWS)]
        sim_count = [[self.grid[i][j].count for j in range(COLS)] for i in range(ROWS)]
        crit = [[self.grid[i][j].critical_mass for j in range(COLS)] for i in range(ROWS)]

        sim_owner[r][c] = 2
        sim_count[r][c] += 1

        # Simulate chain reaction (capped at 100 iterations to prevent infinite loops)
        queue = [(r, c)] if sim_count[r][c] >= crit[r][c] else []
        steps = 0
        while queue and steps < 100:
            steps += 1
            cr, cc = queue.pop(0)
            if sim_count[cr][cc] < crit[cr][cc]:
                continue
            sim_count[cr][cc] -= crit[cr][cc]
            if sim_count[cr][cc] == 0:
                sim_owner[cr][cc] = 0
            for nr, nc in self.get_neighbors(cr, cc):
                sim_owner[nr][nc] = 2
                sim_count[nr][nc] += 1
                if sim_count[nr][nc] >= crit[nr][nc]:
                    queue.append((nr, nc))

        # Score the resulting board state
        score = 0
        ai_orbs = 0
        human_orbs = 0

        for i in range(ROWS):
            for j in range(COLS):
                owner = sim_owner[i][j]
                cnt = sim_count[i][j]
                cm = crit[i][j]

                if owner == 2:
                    ai_orbs += cnt
                    score += cnt * 10
                    # Bonus for controlling corners (cm=2) and edges (cm=3)
                    if cm == 2:
                        score += 15
                    elif cm == 3:
                        score += 8

                    # Check if adjacent to an enemy cell ready to explode
                    vulnerable = False
                    for ni, nj in self.get_neighbors(i, j):
                        if sim_owner[ni][nj] == 1 and sim_count[ni][nj] == crit[ni][nj] - 1:
                            vulnerable = True
                    if vulnerable:
                        score -= 18
                    elif cnt == cm - 1:
                        # Ready to explode safely
                        score += 12

                elif owner == 1:
                    human_orbs += cnt
                    score -= cnt * 10

        # Massive bonus if this move wins the game
        if human_orbs == 0 and self.moves_made[1] > 0:
            score += 10000

        return score

    # --- VISUALS & PARTICLES ---
    def spawn_particles(self, r, c, color):
        cx = MARGIN + c * CELL_SIZE + CELL_SIZE // 2
        cy = HEADER_HEIGHT + r * CELL_SIZE + CELL_SIZE // 2
        for _ in range(14):
            angle = random.uniform(0, 2 * math.pi)
            speed = random.uniform(2, 6)
            self.particles.append({
                "x": cx, "y": cy,
                "vx": math.cos(angle) * speed,
                "vy": math.sin(angle) * speed,
                "life": 18,
                "color": color
            })

    def draw(self, surface):
        surface.fill(BG_COLOR)

        # Header Status
        if self.game_over and self.winner is not None:
            status_text = f"{PLAYER_NAMES[self.winner]} WINS! Press 'R' to Restart"
            color = PLAYER_COLORS[self.winner]
        else:
            status_text = f"Turn: {PLAYER_NAMES[self.turn]}"
            color = PLAYER_COLORS[self.turn]

        title_surf = font_large.render(status_text, True, color)
        surface.blit(title_surf, (MARGIN, 20))

        sub_surf = font_small.render("Click an empty or red cell to place an orb | R: Reset", True, (150, 155, 175))
        surface.blit(sub_surf, (MARGIN, 52))

        # Draw Grid & Orbs
        ticks = pygame.time.get_ticks()
        for r in range(ROWS):
            for c in range(COLS):
                x = MARGIN + c * CELL_SIZE
                y = HEADER_HEIGHT + r * CELL_SIZE
                rect = pygame.Rect(x, y, CELL_SIZE, CELL_SIZE)

                # Grid border colored subtly by current turn
                border_col = PLAYER_COLORS[self.turn] if not self.game_over else GRID_COLOR
                pygame.draw.rect(surface, border_col, rect, 1)

                cell = self.grid[r][c]
                if cell.count > 0 and cell.owner in PLAYER_COLORS:
                    self.draw_orbs(surface, x + CELL_SIZE // 2, y + CELL_SIZE // 2, cell, ticks)

        # Update & Draw Particles
        for p in self.particles[:]:
            p["x"] += p["vx"]
            p["y"] += p["vy"]
            p["life"] -= 1
            if p["life"] <= 0:
                self.particles.remove(p)
            else:
                pygame.draw.circle(surface, p["color"], (int(p["x"]), int(p["y"])), 4)

    def draw_orbs(self, surface, cx, cy, cell, ticks):
        color = PLAYER_COLORS[cell.owner]
        highlight = (
            min(255, color[0] + 90),
            min(255, color[1] + 90),
            min(255, color[2] + 90),
        )
        radius = 13

        # Wiggle effect when cell is 1 orb away from exploding
        wiggle_x, wiggle_y = 0, 0
        if cell.count == cell.critical_mass - 1:
            wiggle_x = math.sin(ticks * 0.03 + cell.r) * 2.5
            wiggle_y = math.cos(ticks * 0.03 + cell.c) * 2.5

        offsets = []
        if cell.count == 1:
            offsets = [(0, 0)]
        elif cell.count == 2:
            offsets = [(-10, 0), (10, 0)]
        else:
            offsets = [(-10, -8), (10, -8), (0, 10)]

        for ox, oy in offsets:
            px = int(cx + ox + wiggle_x)
            py = int(cy + oy + wiggle_y)
            pygame.draw.circle(surface, color, (px, py), radius)
            pygame.draw.circle(surface, highlight, (px - 4, py - 4), 4)


def main():
    game = ChainReactionGame()
    ai_delay = 0

    while True:
        clock.tick(FPS)

        for event in pygame.event.get():
            if event.type == pygame.QUIT:
                pygame.quit()
                sys.exit()

            if event.type == pygame.KEYDOWN and event.key == pygame.K_r:
                game.reset()

            if (
                event.type == pygame.MOUSEBUTTONDOWN
                and event.button == 1
                and not game.game_over
                and not game.animating
                and game.turn == 1
            ):
                mx, my = pygame.mouse.get_pos()
                c = (mx - MARGIN) // CELL_SIZE
                r = (my - HEADER_HEIGHT) // CELL_SIZE
                if 0 <= r < ROWS and 0 <= c < COLS:
                    if game.place_orb(r, c, 1):
                        ai_delay = 25  # Brief pause so AI move feels natural

        # Handle Explosion Animations
        if game.animating:
            game.anim_timer -= 1
            if game.anim_timer <= 0:
                game.process_explosions()

        # Handle Computer AI Turn
        elif not game.game_over and game.turn == 2:
            if ai_delay > 0:
                ai_delay -= 1
            else:
                game.ai_move()

        game.draw(screen)
        pygame.display.flip()


if __name__ == "__main__":
    main()