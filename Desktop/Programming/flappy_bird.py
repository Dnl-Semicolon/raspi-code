import pygame
import random
import sys
import os

# Force window to appear on current display
os.environ['SDL_VIDEO_WINDOW_POS'] = '100,100'
os.environ['SDL_VIDEO_CENTERED'] = '1'

pygame.init()

# Constants
WIDTH, HEIGHT = 400, 600
WHITE = (255, 255, 255)
GREEN = (0, 255, 0)
YELLOW = (255, 255, 0)
BLACK = (0, 0, 0)

class Bird:
    def __init__(self):
        self.x = 50
        self.y = HEIGHT // 2
        self.velocity = 0
        self.gravity = 0.5
        self.jump_strength = -8
        self.size = 20
    
    def jump(self):
        self.velocity = self.jump_strength
    
    def update(self):
        self.velocity += self.gravity
        self.y += self.velocity
    
    def draw(self, screen):
        pygame.draw.circle(screen, YELLOW, (int(self.x), int(self.y)), self.size)

class Pipe:
    def __init__(self, x):
        self.x = x
        self.gap = 150
        self.top_height = random.randint(50, HEIGHT - self.gap - 50)
        self.bottom_y = self.top_height + self.gap
        self.width = 50
        self.speed = 3
    
    def update(self):
        self.x -= self.speed
    
    def draw(self, screen):
        pygame.draw.rect(screen, GREEN, (self.x, 0, self.width, self.top_height))
        pygame.draw.rect(screen, GREEN, (self.x, self.bottom_y, self.width, HEIGHT - self.bottom_y))
    
    def collides_with(self, bird):
        if (bird.x + bird.size > self.x and bird.x - bird.size < self.x + self.width):
            if (bird.y - bird.size < self.top_height or bird.y + bird.size > self.bottom_y):
                return True
        return False

def main():
    screen = pygame.display.set_mode((WIDTH, HEIGHT))
    pygame.display.set_caption("Flappy Bird")
    clock = pygame.time.Clock()
    
    bird = Bird()
    pipes = []
    score = 0
    font = pygame.font.Font(None, 36)
    
    pipe_timer = 0
    
    while True:
        for event in pygame.event.get():
            if event.type == pygame.QUIT:
                pygame.quit()
                sys.exit()
            if event.type == pygame.KEYDOWN:
                if event.key == pygame.K_SPACE:
                    bird.jump()
        
        # Update bird
        bird.update()
        
        # Check boundaries
        if bird.y < 0 or bird.y > HEIGHT:
            main()  # Restart game
        
        # Create pipes
        pipe_timer += 1
        if pipe_timer > 90:
            pipes.append(Pipe(WIDTH))
            pipe_timer = 0
        
        # Update pipes
        for pipe in pipes[:]:
            pipe.update()
            if pipe.x + pipe.width < 0:
                pipes.remove(pipe)
                score += 1
            if pipe.collides_with(bird):
                main()  # Restart game
        
        # Draw everything
        screen.fill(WHITE)
        bird.draw(screen)
        for pipe in pipes:
            pipe.draw(screen)
        
        # Draw score
        score_text = font.render(f"Score: {score}", True, BLACK)
        screen.blit(score_text, (10, 10))
        
        pygame.display.flip()
        clock.tick(60)

if __name__ == "__main__":
    main()