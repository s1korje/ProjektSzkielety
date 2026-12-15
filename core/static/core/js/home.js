
document.addEventListener('DOMContentLoaded', function () {

    const track = document.getElementById('eventsTrack');

    if (track) {

        const leftButton = document.getElementById('scrollLeft');
        const rightButton = document.getElementById('scrollRight');

        leftButton.addEventListener('click', () => {
            track.scrollBy({
                left: -350,
                behavior: 'smooth'
            });
        });

        rightButton.addEventListener('click', () => {
            track.scrollBy({
                left: 350,
                behavior: 'smooth'
            });
        });

        let isDragging = false;
        let startX = 0;
        let scrollStart = 0;

        track.addEventListener('mousedown', (e) => {
            if (e.button !== 0) return;

            isDragging = true;
            startX = e.pageX;
            scrollStart = track.scrollLeft;

            track.classList.add('dragging');
        });

        window.addEventListener('mouseup', () => {
            isDragging = false;
            track.classList.remove('dragging');
        });

        track.addEventListener('mouseleave', () => {
            isDragging = false;
            track.classList.remove('dragging');
        });

        track.addEventListener('mousemove', (e) => {
            if (!isDragging) return;

            e.preventDefault();

            const distance = e.pageX - startX;
            track.scrollLeft = scrollStart - distance;
        });
    }

    const countdown = document.getElementById('event-countdown');
    const countdownSection = document.getElementById('countdown-section');

    if (countdown) {

        const startDate = new Date(countdown.dataset.start).getTime();

        const daysElement = document.getElementById('countdown-days');
        const hoursElement = document.getElementById('countdown-hours');
        const minutesElement = document.getElementById('countdown-minutes');
        const secondsElement = document.getElementById('countdown-seconds');

        let timer = null;

        function updateCountdown() {

            const distance = startDate - Date.now();

            if (distance <= 0) {
                countdownSection.remove();

                if (timer !== null) {
                    clearInterval(timer);
                }

                return;
            }

            const days = Math.floor(distance / 86400000);
            const hours = Math.floor((distance % 86400000) / 3600000);
            const minutes = Math.floor((distance % 3600000) / 60000);
            const seconds = Math.floor((distance % 60000) / 1000);

            daysElement.textContent = String(days).padStart(2, '0');
            hoursElement.textContent = String(hours).padStart(2, '0');
            minutesElement.textContent = String(minutes).padStart(2, '0');
            secondsElement.textContent = String(seconds).padStart(2, '0');
        }

        updateCountdown();
        timer = setInterval(updateCountdown, 1000);
    }

});
