/* Render manuscript equations after MathJax is ready and on Material page
 * changes. Arithmatex wraps only mathematical content in its own class. */
window.MathJax = {
  tex: {
    inlineMath: [["\\(", "\\)"]],
    displayMath: [["\\[", "\\]"]],
    processEscapes: true,
    tags: "ams",
  },
  options: {
    ignoreHtmlClass: ".*",
    processHtmlClass: "arithmatex",
  },
  startup: {
    typeset: false,
    ready: function () {
      MathJax.startup.defaultReady();
      MathJax.startup.promise.then(function () {
        let pending = Promise.resolve();
        document$.subscribe(function () {
          pending = pending.then(function () {
            MathJax.typesetClear();
            MathJax.texReset();
            return MathJax.typesetPromise();
          }).catch(function (error) {
            console.error("Manuscript equation rendering failed", error);
          });
        });
      });
    },
  },
};
