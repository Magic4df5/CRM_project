document.addEventListener('DOMContentLoaded', () => {
    const canvas = document.getElementById('snow-canvas');
    const ctx = canvas.getContext('2d');

    let width = canvas.width = window.innerWidth;
    let height = canvas.height = window.innerHeight;

    window.addEventListener('resize', () => {
        width = canvas.width = window.innerWidth;
        height = canvas.height = window.innerHeight;
    });

    const snowflakesCount = 95;
    const snowflakes = [];

    class Snowflake {
        constructor() {
            this.reset(true);
        }

        reset(initial = false) {
            this.x = Math.random() * width;
            this.y = initial ? Math.random() * height : -10;
            this.radius = Math.random() * 2.6 + 0.8;
            this.speedY = Math.random() * 0.9 + 0.35;
            this.speedX = Math.random() * 0.5 - 0.25;
            this.swing = Math.random() * Math.PI * 2;
            this.swingSpeed = Math.random() * 0.015 + 0.005;
            this.opacity = Math.random() * 0.55 + 0.2;
            this.isCrystal = Math.random() > 0.78;
        }

        update() {
            this.swing += this.swingSpeed;
            this.y += this.speedY;
            this.x += this.speedX + Math.sin(this.swing) * 0.35;

            if (this.y > height + 10 || this.x < -20 || this.x > width + 20) {
                this.reset(false);
            }
        }

        draw() {
            ctx.save();
            ctx.globalAlpha = this.opacity;
            ctx.strokeStyle = '#efe6fa';
            ctx.fillStyle = '#efe6fa';

            if (this.isCrystal && this.radius > 1.8) {
                const size = this.radius * 2.2;
                ctx.translate(this.x, this.y);
                ctx.rotate(this.swing * 0.5);
                ctx.lineWidth = 0.8;

                for (let i = 0; i < 3; i++) {
                    ctx.rotate(Math.PI / 3);
                    ctx.beginPath();
                    ctx.moveTo(-size, 0);
                    ctx.lineTo(size, 0);
                    ctx.stroke();
                }
            } else {
                ctx.beginPath();
                ctx.arc(this.x, this.y, this.radius, 0, Math.PI * 2);
                ctx.fill();
            }

            ctx.restore();
        }
    }

    for (let i = 0; i < snowflakesCount; i++) {
        snowflakes.push(new Snowflake());
    }

    function animate() {
        ctx.clearRect(0, 0, width, height);
        for (const flake of snowflakes) {
            flake.update();
            flake.draw();
        }
        requestAnimationFrame(animate);
    }

    animate();
});
