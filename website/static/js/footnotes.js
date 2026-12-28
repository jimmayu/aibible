(function () {
  var popover = null;
  var activeRef = null;
  var hideTimeout = null;

  function createPopover() {
    popover = document.createElement("div");
    popover.className = "footnote-popover";
    document.body.appendChild(popover);
    popover.addEventListener("mouseenter", function () {
      if (hideTimeout) clearTimeout(hideTimeout);
    });
    popover.addEventListener("mouseleave", hidePopover);
  }

  function showPopover(ref, node) {
    if (!popover) createPopover();
    popover.replaceChildren(node);
    popover.classList.add("active");

    var rect = ref.getBoundingClientRect();
    var popoverRect = popover.getBoundingClientRect();
    var top = rect.top - popoverRect.height - 10;
    var left = rect.left + rect.width / 2 - popoverRect.width / 2;

    if (top < 10) top = rect.bottom + 10;
    if (left < 10) left = 10;
    else if (left + popoverRect.width > window.innerWidth - 10) {
      left = window.innerWidth - popoverRect.width - 10;
    }

    popover.style.top = top + "px";
    popover.style.left = left + "px";
    activeRef = ref;
  }

  function hidePopover() {
    if (!popover) return;
    popover.classList.remove("active");
    activeRef = null;
  }

  function footnoteNode(footnoteId) {
    var footnote = document.getElementById(footnoteId);
    if (!footnote) return null;
    var source = footnote.querySelector(".fn-text");
    if (!source) return null;
    var clone = source.cloneNode(true);
    return clone;
  }

  function handleRefInteraction(event) {
    var ref = event.currentTarget;
    var footnoteId = ref.getAttribute("data-footnote-id");
    var node = footnoteNode(footnoteId);
    if (!node) return;

    var isMobile = window.matchMedia("(max-width: 768px)").matches;

    if (event.type === "mouseenter" && !isMobile) {
      if (hideTimeout) clearTimeout(hideTimeout);
      showPopover(ref, node);
    } else if (event.type === "mouseleave" && !isMobile) {
      hideTimeout = setTimeout(hidePopover, 300);
    } else if (event.type === "click") {
      if (isMobile) {
        if (activeRef === ref) return;
        event.preventDefault();
        showPopover(ref, node);
      } else {
        event.preventDefault();
        var target = document.getElementById(footnoteId);
        if (target) target.scrollIntoView({ behavior: "smooth" });
      }
    }
  }

  document.querySelectorAll(".footnote-ref").forEach(function (ref) {
    ref.addEventListener("mouseenter", handleRefInteraction);
    ref.addEventListener("mouseleave", handleRefInteraction);
    ref.addEventListener("click", handleRefInteraction);
  });

  document.addEventListener("click", function (event) {
    if (popover && !popover.contains(event.target) && !event.target.closest(".footnote-ref")) {
      hidePopover();
    }
  });
})();
