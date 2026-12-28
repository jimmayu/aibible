(function () {
  var bookSelect = document.getElementById("book-select");
  if (bookSelect) {
    bookSelect.addEventListener("change", function (event) {
      if (event.target.value) {
        window.location.href = "/books/" + event.target.value + "/";
      }
    });
  }

  var themeToggle = document.getElementById("theme-toggle");
  if (themeToggle) {
    themeToggle.addEventListener("click", function () {
      var dark = document.documentElement.classList.toggle("dark");
      localStorage.setItem("theme", dark ? "dark" : "light");
    });
  }
})();
