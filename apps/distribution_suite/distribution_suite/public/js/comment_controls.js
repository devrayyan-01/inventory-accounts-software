(() => {
  if (!frappe.boot?.distribution_navigation) return;
  const Control = frappe.ui.form.ControlComment.prototype;
  const bindEvents = Control.bind_events;
  Control.bind_events = function () {
    bindEvents.call(this);
    this.quill.root.addEventListener('keydown', event => {
      if (event.key !== 'Enter' || event.shiftKey || event.altKey || event.isComposing || event.keyCode === 229) return;
      if (this.quill.getModule('mention')?.isOpen) return;
      event.preventDefault();
      event.stopImmediatePropagation();
      if (this.quill.isEnabled() && !this.button.prop('disabled')) this.submit();
    }, true);
    this.quill.root.dataset.placeholder = __('Write a comment…');
    if (!this.no_wrapper) {
      $('<small class="distribution-comment-hint"></small>')
        .text(__('Enter to post · Shift+Enter for a new line · @ to mention a user'))
        .insertBefore(this.button);
    }
  };
  const Footer = frappe.ui.form.Footer.prototype;
  const makeCommentBox = Footer.make_comment_box;
  Footer.make_comment_box = function () {
    makeCommentBox.call(this);
    const frm = this.frm, box = frm.comment_box;
    box.on_submit = async content => {
      if (box.button.prop('disabled') || (!strip_html(content).trim() && !content.includes('img'))) return;
      const doctype = frm.doctype, name = frm.docname, info = frm.get_docinfo();
      box.disable();
      try {
        const comment = await frappe.xcall('frappe.desk.form.utils.add_comment', {
          reference_doctype: doctype, reference_name: name, content,
          comment_email: frappe.session.user, comment_by: frappe.session.user_fullname,
        });
        // Render the confirmed save even when the document socket event is missed.
        info.comments ??= [];
        if (!info.comments.some(row => row.name === comment.name)) info.comments.push(comment);
        if (frm.doctype === doctype && frm.docname === name) {
          box.set_value('');
          frm.timeline.refresh();
          this.refresh_comments_count();
        }
        frappe.utils.play_sound('click');
      } catch (_) {
        // The native request displays the error; retain the draft for retry.
      } finally {
        box.enable();
      }
    };
  };
  const makeTimeline = Footer.make_timeline;
  function removePublicationActions(wrapper) {
    wrapper.find('.more-actions .dropdown-item').filter((_, el) =>
      [__('Publish'), __('Unpublish')].includes(el.textContent.trim())).remove();
  }
  Footer.make_timeline = function () {
    makeTimeline.call(this);
    const timeline = this.frm.timeline, setupActions = timeline.setup_comment_actions;
    const refreshTimeline = timeline.refresh;
    timeline.refresh = function () {
      // Native socket "add" can arrive after the HTTP response and appends again.
      const info = this.frm.get_docinfo(), seen = new Set();
      info.comments = (info.comments || []).filter(comment => {
        if (seen.has(comment.name)) return false;
        seen.add(comment.name);
        return true;
      });
      return refreshTimeline.call(this);
    };
    timeline.setup_comment_actions = function (wrapper, doc) {
      setupActions.call(this, wrapper, doc);
      removePublicationActions(wrapper);
    };
    removePublicationActions(timeline.wrapper);
  };
  const refresh = Footer.refresh;
  Footer.refresh = function () {
    refresh.call(this);
    const frm = this.frm, actions = frm.page.page_actions;
    if (!actions) return;
    let button = actions.find('.distribution-comments-toggle');
    if (frm.doc.__islocal) { button.remove(); return; }
    frm.distribution_comments_open ??= true;
    if (!button.length) {
      button = $('<button type="button" class="btn btn-default btn-sm distribution-comments-toggle"></button>')
        .append(frappe.utils.icon('message-circle', 'sm')).append('<span></span>').prependTo(actions);
    }
    const sync = () => {
      this.wrapper.toggleClass('distribution-comments-open', frm.distribution_comments_open)
        .toggleClass('distribution-comments-closed', !frm.distribution_comments_open);
      button.attr('aria-expanded', String(frm.distribution_comments_open))
        .find('span').text(__(frm.distribution_comments_open ? 'Close comments' : 'View comments'));
    };
    button.off('click.distributionComments').on('click.distributionComments', () => {
      frm.distribution_comments_open = !frm.distribution_comments_open;
      sync();
      if (frm.distribution_comments_open) frm.comment_box.quill.root.scrollIntoView({block:'center'});
    });
    sync();
  };
})();
