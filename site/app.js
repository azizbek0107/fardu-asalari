// Public website of the farm. Data: GET /api/v1/public/info; orders: POST /api/v1/public/order-requests.
(function () {
  "use strict";
  var API = "/api/v1/public";
  var CATEGORY = {
    HONEY: "Asal", COMB_HONEY: "Mumli asal", WAX: "Mum", PROPOLIS: "Propolis", POLLEN: "Gulchang",
    BEE_BREAD: "Perga", ROYAL_JELLY: "Ona suti", BEE_PACKAGE: "Ari paketi", QUEEN: "Ona ari", OTHER: "Boshqa",
  };
  var UNIT = { KG: "kg", G: "g", L: "l", PIECE: "dona" };
  var $ = function (sel) { return document.querySelector(sel); };

  function money(value) {
    var whole = String(value).split(".")[0];
    return whole.replace(/\B(?=(\d{3})+(?!\d))/g, " ") + " so'm";
  }
  function el(tag, cls, text) {
    var node = document.createElement(tag);
    if (cls) node.className = cls;
    if (text != null) node.textContent = text;
    return node;
  }
  function phoneText(p) {
    var m = /^\+998(\d{2})(\d{3})(\d{2})(\d{2})$/.exec(p || "");
    return m ? "+998 " + m[1] + " " + m[2] + "-" + m[3] + "-" + m[4] : p;
  }

  // Theme
  $("#themeBtn").addEventListener("click", function () {
    var root = document.documentElement;
    root.dataset.theme = root.dataset.theme === "light" ? "dark" : "light";
    try { localStorage.setItem("aa-site-theme", root.dataset.theme); } catch (e) {}
  });

  // Reveal on scroll
  if (document.documentElement.classList.contains("motion") && "IntersectionObserver" in window) {
    var io = new IntersectionObserver(function (entries) {
      entries.forEach(function (e) {
        if (e.isIntersecting) { e.target.classList.add("in"); io.unobserve(e.target); }
      });
    }, { threshold: 0.15 });
    document.querySelectorAll(".reveal").forEach(function (n) { io.observe(n); });
  } else {
    document.querySelectorAll(".reveal").forEach(function (n) { n.classList.add("in"); });
  }

  // Static config
  var site = window.SITE || {};
  $("#hours").textContent = site.hours || "";
  if (site.telegram) { $("#tgLink").href = site.telegram; $("#tgLink").hidden = false; }
  $("#year").textContent = new Date().getFullYear();

  function renderProducts(products) {
    var box = $("#products");
    box.textContent = "";
    if (!products.length) { box.appendChild(el("p", "muted", "Hozircha mahsulot ro'yxati bo'sh.")); return; }
    var select = $("#fProduct");
    products.forEach(function (p) {
      var card = el("article", "plan reveal in");
      card.appendChild(el("p", "eyebrow", CATEGORY[p.category] || p.category));
      card.appendChild(el("h3", null, p.name));
      var price = el("p", "price", money(p.price));
      price.appendChild(el("span", "muted", " / " + (UNIT[p.unit] || p.unit)));
      card.appendChild(price);
      if (p.description) card.appendChild(el("p", "muted", p.description));
      card.appendChild(el("p", p.in_stock ? "tick" : "muted", p.in_stock ? "✓ Sotuvda bor" : "Hozir tugagan — buyurtma qabul qilinadi"));
      box.appendChild(card);
      var option = el("option", null, p.name);
      option.value = p.name;
      select.appendChild(option);
    });
  }

  fetch(API + "/info")
    .then(function (r) { if (!r.ok) throw new Error(); return r.json(); })
    .then(function (info) {
      document.querySelectorAll("[data-farm-name]").forEach(function (n) { n.textContent = info.farm_name; });
      document.title = info.farm_name + " — tabiiy asal fermasi";
      $("[data-count=apiaries]").textContent = info.apiaries;
      $("[data-count=colonies]").textContent = info.colonies;
      $("[data-count=products]").textContent = info.products.length;
      if (info.phone) { $("#phoneLink").textContent = phoneText(info.phone); $("#phoneLink").href = "tel:" + info.phone; }
      $("#address").textContent = info.address || "";
      $("#mapLink").href = "https://www.google.com/maps/search/?api=1&query=" + encodeURIComponent(info.address || info.farm_name);
      renderProducts(info.products);
    })
    .catch(function () {
      $("#products").textContent = "";
      $("#products").appendChild(el("p", "muted", "Narxlarni yuklab bo'lmadi. Iltimos, telefon orqali so'rang."));
    });

  // Order form
  var form = $("#orderForm");
  var msg = $("#formMsg");
  form.addEventListener("submit", function (event) {
    event.preventDefault();
    msg.className = "form-msg";
    var name = $("#fName").value.trim();
    var phone = $("#fPhone").value.replace(/\D/g, "");
    if (name.length < 2) { msg.textContent = "Ismingizni yozing."; msg.classList.add("err"); $("#fName").focus(); return; }
    if (!(phone.length === 9 || (phone.length === 12 && phone.indexOf("998") === 0))) {
      msg.textContent = "Telefon raqamini +998 XX XXX XX XX ko'rinishida yozing."; msg.classList.add("err"); $("#fPhone").focus(); return;
    }
    var button = $("#fSubmit");
    button.disabled = true;
    fetch(API + "/order-requests", {
      method: "POST",
      headers: { "Content-Type": "application/json" },
      body: JSON.stringify({
        name: name,
        phone: $("#fPhone").value,
        product: $("#fProduct").value,
        quantity: $("#fQty").value,
        comment: $("#fComment").value,
        website: form.website.value,
      }),
    })
      .then(function (r) {
        return r.json().then(function (body) {
          if (!r.ok) throw new Error((body.error && body.error.message) || "Xatolik");
          return body;
        });
      })
      .then(function (body) { msg.textContent = body.message; msg.classList.add("ok"); form.reset(); })
      .catch(function (e) { msg.textContent = e.message || "Yuborib bo'lmadi. Telefon orqali bog'laning."; msg.classList.add("err"); })
      .finally(function () { button.disabled = false; });
  });
})();
