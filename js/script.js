// MOUSE MOVEMENT PARALLAX

document.addEventListener("mousemove", function(event) {

    const x = (window.innerWidth / 2 - event.clientX) / 30;
    const y = (window.innerHeight / 2 - event.clientY) / 30;

    document.querySelectorAll(".floating-card").forEach((card, index) => {

        const intensity = (index + 1) * 0.3;

        card.style.marginLeft = `${x * intensity}px`;
        card.style.marginTop = `${y * intensity}px`;

    });

});


// 3D CARD TILT

document.querySelectorAll(".tilt").forEach(card => {

    card.addEventListener("mousemove", event => {

        const rect = card.getBoundingClientRect();

        const x = event.clientX - rect.left;
        const y = event.clientY - rect.top;

        const rotateX = (rect.height / 2 - y) / 15;
        const rotateY = (x - rect.width / 2) / 15;

        card.style.transform =
            `perspective(1000px) rotateX(${rotateX}deg) rotateY(${rotateY}deg)`;

    });

    card.addEventListener("mouseleave", () => {

        card.style.transform =
            "perspective(1000px) rotateX(0) rotateY(0)";

    });

});