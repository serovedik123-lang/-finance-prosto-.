(() => {
  const year = document.getElementById("year");
  if (year) year.textContent = new Date().getFullYear();

  const cards = Array.from(document.querySelectorAll(".category-card"));
  const grid = document.getElementById("deal-grid");
  const empty = document.getElementById("empty-state");
  const reset = document.getElementById("reset-category");
  let deals = [];
  let activeCategory = "";

  const safeHttpUrl = (value) => {
    try {
      const url = new URL(value, window.location.origin);
      return url.protocol === "https:" || url.protocol === "http:" ? url.href : "";
    } catch {
      return "";
    }
  };

  function render() {
    if (!grid || !empty) return;
    const visible = deals.filter((deal) =>
      (!activeCategory || deal.category === activeCategory)
    );
    grid.replaceChildren();

    visible.forEach((deal) => {
      const card = document.createElement("article");
      card.className = "deal-card";

      if (deal.image && safeHttpUrl(deal.image)) {
        const image = document.createElement("img");
        image.className = "deal-image";
        image.src = safeHttpUrl(deal.image);
        image.alt = "";
        image.loading = "lazy";
        card.appendChild(image);
      } else {
        const placeholder = document.createElement("div");
        placeholder.className = "deal-placeholder";
        placeholder.textContent = "✳";
        card.appendChild(placeholder);
      }

      const body = document.createElement("div");
      body.className = "deal-body";
      const category = document.createElement("span");
      category.className = "deal-category";
      category.textContent = deal.category || "Находка";
      const title = document.createElement("h3");
      title.textContent = deal.title;
      const description = document.createElement("p");
      description.textContent = deal.description || "";
      body.append(category, title, description);

      if (deal.price) {
        const price = document.createElement("div");
        price.className = "deal-price";
        price.textContent = deal.price;
        body.appendChild(price);
      }

      const link = document.createElement("a");
      link.className = "button button-dark";
      link.href = safeHttpUrl(deal.url);
      link.target = "_blank";
      link.rel = "nofollow sponsored noopener";
      link.textContent = "Посмотреть предложение ↗";
      body.appendChild(link);
      card.appendChild(body);
      grid.appendChild(card);
    });

    grid.hidden = visible.length === 0;
    empty.hidden = visible.length > 0;
    if (visible.length === 0 && activeCategory) {
      const heading = empty.querySelector("h3");
      const message = empty.querySelector("p");
      if (heading) heading.textContent = "В этой категории пока нет предложений";
      if (message) message.textContent = "Мы добавим сюда товары, когда появятся проверенные предложения с рабочими партнёрскими ссылками.";
    } else if (visible.length === 0) {
      const heading = empty.querySelector("h3");
      const message = empty.querySelector("p");
      if (heading) heading.textContent = "Скоро здесь будут реальные предложения";
      if (message) message.textContent = "Сейчас мы настраиваем каталог и подключаем партнёрские ссылки. Не будем показывать выдуманные скидки или вести на непроверенные магазины.";
    }

    cards.forEach((card) => {
      const selected = card.dataset.category === activeCategory;
      card.classList.toggle("active", selected);
      card.setAttribute("aria-pressed", String(selected));
    });
  }

  cards.forEach((card) => {
    card.addEventListener("click", () => {
      activeCategory = activeCategory === card.dataset.category ? "" : card.dataset.category;
      render();
      document.getElementById("offers")?.scrollIntoView({ behavior: "smooth", block: "start" });
    });
  });

  reset?.addEventListener("click", () => {
    activeCategory = "";
    render();
  });

  fetch("./offers.json", { cache: "no-store" })
    .then((response) => {
      if (!response.ok) throw new Error("offers unavailable");
      return response.json();
    })
    .then((data) => {
      if (!Array.isArray(data)) return;
      deals = data.filter((deal) =>
        deal && typeof deal.title === "string" &&
        typeof deal.url === "string" && safeHttpUrl(deal.url)
      );
      render();
    })
    .catch(() => render());
})();
