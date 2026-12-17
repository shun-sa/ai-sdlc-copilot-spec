// trace: CMP-001, IF-028
// 確認ダイアログ（data-confirm 属性のフォームは送信時に window.confirm を表示し、取消時は送信しない）と、
// 更新フォームの送信ボタンの無効化（二重送信の抑止。サーバー側の二重送信ガードと併用する）。
(function () {
  'use strict';

  document.addEventListener('submit', function (event) {
    var form = event.target;
    if (!(form instanceof HTMLFormElement)) {
      return;
    }
    var message = form.getAttribute('data-confirm');
    if (message && !window.confirm(message)) {
      event.preventDefault();
      return;
    }
    if ((form.getAttribute('method') || '').toLowerCase() !== 'post') {
      return;
    }
    if (form.getAttribute('data-submitted') === 'true') {
      event.preventDefault();
      return;
    }
    form.setAttribute('data-submitted', 'true');
    window.setTimeout(function () {
      var buttons = form.querySelectorAll('button[type="submit"], input[type="submit"]');
      for (var i = 0; i < buttons.length; i += 1) {
        buttons[i].disabled = true;
      }
    }, 0);
  });

  window.addEventListener('pageshow', function () {
    var forms = document.querySelectorAll('form[data-submitted="true"]');
    for (var i = 0; i < forms.length; i += 1) {
      forms[i].removeAttribute('data-submitted');
      var buttons = forms[i].querySelectorAll('button[type="submit"], input[type="submit"]');
      for (var j = 0; j < buttons.length; j += 1) {
        buttons[j].disabled = false;
      }
    }
  });
}());
