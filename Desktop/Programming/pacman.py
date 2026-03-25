import pygame
import sys
import random
from enum import Enum

pygame.init()

# Constants
WINDOW_WIDTH = 800
WINDOW_HEIGHT = 600
CELL_SIZE = 20
MAZE_WIDTH = WINDOW_WIDTH // CELL_SIZE
MAZE_HEIGHT = WINDOW_HEIGHT // CELL_SIZE

# Colors
BLACK = (0, 0, 0)
BLUE = (0, 0, 255)
YELLOW = (255, 255, 0)
WHITE = (255, 255, 255)
RED = (255, 0, 0)
PINK = (255, 184, 255)
CYAN = (0, 255, 255)
ORANGE = (255, 165, 0)
GREEN = (0, 255, 0)

class Direction(Enum):
    UP = (0, -1)
    DOWN = (0, 1)
    LEFT = (-1, 0)
    RIGHT = (1, 0)

class GameState(Enum):
    PLAYING = 1
    GAME_OVER = 2
    WIN = 3

class Pacman:
    def __init__(self, x, y):
        self.x = x
        self.y = y
        self.direction = Direction.RIGHT
        self.next_direction = Direction.RIGHT
        
    def update(self, maze):
        # Try to change direction if possible
        next_x = self.x + self.next_direction.value[0]
        next_y = self.y + self.next_direction.value[1]
        
        if maze.is_valid_move(next_x, next_y):
            self.direction = self.next_direction
        
        # Move in current direction
        new_x = self.x + self.direction.value[0]
        new_y = self.y + self.direction.value[1]
        
        if maze.is_valid_move(new_x, new_y):
            self.x = new_x
            self.y = new_y
    
    def set_direction(self, direction):
        self.next_direction = direction

class Ghost:
    def __init__(self, x, y, color, mode_timer=0):
        self.x = x
        self.y = y
        self.color = color
        self.direction = random.choice(list(Direction))
        self.vulnerable = False
        self.vulnerable_timer = 0
        self.mode_timer = mode_timer
        
    def update(self, maze, pacman):
        if self.vulnerable_timer > 0:
            self.vulnerable_timer -= 1
            if self.vulnerable_timer == 0:
                self.vulnerable = False
        
        # Simple AI: try to move toward pacman when not vulnerable
        if not self.vulnerable:
            self._chase_pacman(maze, pacman)
        else:
            self._flee_pacman(maze, pacman)
    
    def _chase_pacman(self, maze, pacman):
        possible_moves = []
        for direction in Direction:
            new_x = self.x + direction.value[0]
            new_y = self.y + direction.value[1]
            if maze.is_valid_move(new_x, new_y):
                distance = abs(new_x - pacman.x) + abs(new_y - pacman.y)
                possible_moves.append((direction, distance))
        
        if possible_moves:
            # Choose move that gets closest to pacman
            best_move = min(possible_moves, key=lambda x: x[1])
            self.direction = best_move[0]
            self.x += self.direction.value[0]
            self.y += self.direction.value[1]
    
    def _flee_pacman(self, maze, pacman):
        possible_moves = []
        for direction in Direction:
            new_x = self.x + direction.value[0]
            new_y = self.y + direction.value[1]
            if maze.is_valid_move(new_x, new_y):
                distance = abs(new_x - pacman.x) + abs(new_y - pacman.y)
                possible_moves.append((direction, distance))
        
        if possible_moves:
            # Choose move that gets farthest from pacman
            best_move = max(possible_moves, key=lambda x: x[1])
            self.direction = best_move[0]
            self.x += self.direction.value[0]
            self.y += self.direction.value[1]
    
    def make_vulnerable(self):
        self.vulnerable = True
        self.vulnerable_timer = 300  # 5 seconds at 60 FPS

class Maze:
    def __init__(self):
        self.width = MAZE_WIDTH
        self.height = MAZE_HEIGHT
        self.walls = set()
        self.dots = set()
        self.power_pellets = set()
        self._generate_maze()
    
    def _generate_maze(self):
        # Create border walls
        for x in range(self.width):
            self.walls.add((x, 0))
            self.walls.add((x, self.height - 1))
        for y in range(self.height):
            self.walls.add((0, y))
            self.walls.add((self.width - 1, y))
        
        # Add some internal walls for complexity
        wall_patterns = [
            # Horizontal walls
            [(x, 5) for x in range(5, 15)],
            [(x, 10) for x in range(25, 35)],
            [(x, 15) for x in range(10, 20)],
            [(x, 20) for x in range(30, 38)],
            # Vertical walls
            [(10, y) for y in range(8, 13)],
            [(25, y) for y in range(3, 8)],
            [(30, y) for y in range(12, 18)],
            [(15, y) for y in range(22, 27)],
            # Box patterns
            [(x, 25) for x in range(8, 12)] + [(8, y) for y in range(25, 28)] + [(11, y) for y in range(25, 28)],
        ]
        
        for pattern in wall_patterns:
            for wall in pattern:
                if 0 < wall[0] < self.width - 1 and 0 < wall[1] < self.height - 1:
                    self.walls.add(wall)
        
        # Place dots everywhere except walls and starting positions
        for x in range(1, self.width - 1):
            for y in range(1, self.height - 1):
                if (x, y) not in self.walls:
                    # Don't place dots near starting positions
                    if not (18 <= x <= 22 and 13 <= y <= 17):
                        self.dots.add((x, y))
        
        # Place power pellets in corners
        power_positions = [(2, 2), (self.width - 3, 2), (2, self.height - 3), (self.width - 3, self.height - 3)]
        for pos in power_positions:
            if pos not in self.walls:
                self.power_pellets.add(pos)
                self.dots.discard(pos)
    
    def is_valid_move(self, x, y):
        return 0 <= x < self.width and 0 <= y < self.height and (x, y) not in self.walls
    
    def eat_dot(self, x, y):
        if (x, y) in self.dots:
            self.dots.remove((x, y))
            return 10
        return 0
    
    def eat_power_pellet(self, x, y):
        if (x, y) in self.power_pellets:
            self.power_pellets.remove((x, y))
            return 50
        return 0

class Game:
    def __init__(self):
        self.screen = pygame.display.set_mode((WINDOW_WIDTH, WINDOW_HEIGHT))
        pygame.display.set_caption("Pacman Game")
        self.clock = pygame.time.Clock()
        self.font = pygame.font.Font(None, 36)
        
        self.maze = Maze()
        self.pacman = Pacman(20, 15)
        self.ghosts = [
            Ghost(18, 13, RED),
            Ghost(19, 13, PINK, 60),
            Ghost(20, 13, CYAN, 120),
            Ghost(21, 13, ORANGE, 180)
        ]
        
        self.score = 0
        self.lives = 3
        self.state = GameState.PLAYING
        self.move_timer = 0
        self.move_delay = 8  # Frames between moves
        
    def handle_events(self):
        for event in pygame.event.get():
            if event.type == pygame.QUIT:
                return False
            elif event.type == pygame.KEYDOWN:
                if self.state == GameState.PLAYING:
                    if event.key == pygame.K_UP:
                        self.pacman.set_direction(Direction.UP)
                    elif event.key == pygame.K_DOWN:
                        self.pacman.set_direction(Direction.DOWN)
                    elif event.key == pygame.K_LEFT:
                        self.pacman.set_direction(Direction.LEFT)
                    elif event.key == pygame.K_RIGHT:
                        self.pacman.set_direction(Direction.RIGHT)
                elif self.state in [GameState.GAME_OVER, GameState.WIN]:
                    if event.key == pygame.K_SPACE:
                        self.restart_game()
        return True
    
    def update(self):
        if self.state != GameState.PLAYING:
            return
        
        self.move_timer += 1
        if self.move_timer >= self.move_delay:
            self.move_timer = 0
            
            # Update pacman
            self.pacman.update(self.maze)
            
            # Check dot collection
            dot_score = self.maze.eat_dot(self.pacman.x, self.pacman.y)
            self.score += dot_score
            
            # Check power pellet collection
            pellet_score = self.maze.eat_power_pellet(self.pacman.x, self.pacman.y)
            if pellet_score > 0:
                self.score += pellet_score
                for ghost in self.ghosts:
                    ghost.make_vulnerable()
            
            # Update ghosts
            for ghost in self.ghosts:
                ghost.update(self.maze, self.pacman)
                
                # Check collision with pacman
                if ghost.x == self.pacman.x and ghost.y == self.pacman.y:
                    if ghost.vulnerable:
                        # Eat ghost
                        self.score += 200
                        ghost.x, ghost.y = 19, 13  # Reset ghost position
                        ghost.vulnerable = False
                        ghost.vulnerable_timer = 0
                    else:
                        # Pacman dies
                        self.lives -= 1
                        if self.lives <= 0:
                            self.state = GameState.GAME_OVER
                        else:
                            self.pacman.x, self.pacman.y = 20, 15  # Reset pacman position
            
            # Check win condition
            if not self.maze.dots and not self.maze.power_pellets:
                self.state = GameState.WIN
    
    def draw(self):
        self.screen.fill(BLACK)
        
        # Draw maze walls
        for wall in self.maze.walls:
            rect = pygame.Rect(wall[0] * CELL_SIZE, wall[1] * CELL_SIZE, CELL_SIZE, CELL_SIZE)
            pygame.draw.rect(self.screen, BLUE, rect)
        
        # Draw dots
        for dot in self.maze.dots:
            center = (dot[0] * CELL_SIZE + CELL_SIZE // 2, dot[1] * CELL_SIZE + CELL_SIZE // 2)
            pygame.draw.circle(self.screen, WHITE, center, 2)
        
        # Draw power pellets
        for pellet in self.maze.power_pellets:
            center = (pellet[0] * CELL_SIZE + CELL_SIZE // 2, pellet[1] * CELL_SIZE + CELL_SIZE // 2)
            pygame.draw.circle(self.screen, WHITE, center, 6)
        
        # Draw pacman
        pacman_rect = pygame.Rect(self.pacman.x * CELL_SIZE + 2, self.pacman.y * CELL_SIZE + 2, 
                                 CELL_SIZE - 4, CELL_SIZE - 4)
        pygame.draw.ellipse(self.screen, YELLOW, pacman_rect)
        
        # Draw ghosts
        for ghost in self.ghosts:
            color = BLUE if ghost.vulnerable else ghost.color
            ghost_rect = pygame.Rect(ghost.x * CELL_SIZE + 2, ghost.y * CELL_SIZE + 2, 
                                   CELL_SIZE - 4, CELL_SIZE - 4)
            pygame.draw.ellipse(self.screen, color, ghost_rect)
        
        # Draw UI
        score_text = self.font.render(f"Score: {self.score}", True, WHITE)
        lives_text = self.font.render(f"Lives: {self.lives}", True, WHITE)
        self.screen.blit(score_text, (10, 10))
        self.screen.blit(lives_text, (10, 50))
        
        if self.state == GameState.GAME_OVER:
            game_over_text = self.font.render("GAME OVER - Press SPACE to restart", True, RED)
            text_rect = game_over_text.get_rect(center=(WINDOW_WIDTH // 2, WINDOW_HEIGHT // 2))
            self.screen.blit(game_over_text, text_rect)
        elif self.state == GameState.WIN:
            win_text = self.font.render("YOU WIN! - Press SPACE to restart", True, GREEN)
            text_rect = win_text.get_rect(center=(WINDOW_WIDTH // 2, WINDOW_HEIGHT // 2))
            self.screen.blit(win_text, text_rect)
        
        pygame.display.flip()
    
    def restart_game(self):
        self.maze = Maze()
        self.pacman = Pacman(20, 15)
        self.ghosts = [
            Ghost(18, 13, RED),
            Ghost(19, 13, PINK, 60),
            Ghost(20, 13, CYAN, 120),
            Ghost(21, 13, ORANGE, 180)
        ]
        self.score = 0
        self.lives = 3
        self.state = GameState.PLAYING
        self.move_timer = 0
    
    def run(self):
        running = True
        while running:
            running = self.handle_events()
            self.update()
            self.draw()
            self.clock.tick(60)
        
        pygame.quit()
        sys.exit()

if __name__ == "__main__":
    game = Game()
    game.run()