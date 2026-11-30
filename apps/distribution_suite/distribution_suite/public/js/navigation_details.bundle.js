import { chartColours, palette, shuffledPalette } from './chart_colours.mjs';
import { productTagHues, tagHue } from './product_tags.mjs';
import { decorateChartAppearance } from './chart_appearance.mjs';
import './comment_controls.js';

(() => {
  if (!frappe.boot?.distribution_navigation) return;
  function addBackButton() {
    const actions = $('.page-container:visible .page-head .page-actions')[0];
    if (!actions || actions.querySelector('.distribution-back')) return;
    $('<button type="button" class="btn btn-default btn-sm distribution-back"></button>')
      .attr({'aria-label':__('Go back'), title:__('Go back')})
      .append(frappe.utils.icon('arrow-left', 'sm')).append($('<span></span>').text(__('Back')))
      .on('click', () => {
        const current = frappe.get_route();
        const previous = (frappe.route_history || []).slice(0, -1).reverse().find(route =>
          route.length && route[0] !== 'desktop' && JSON.stringify(route) !== JSON.stringify(current) &&
          !(current[0] === 'Form' && route[0] === 'Form' && current[1] === route[1] &&
            String(current[2]).startsWith('new-') && String(route[2]).startsWith('new-')));
        if (previous) {
          frappe.set_route(previous);
        } else {
          const target = frappe.app.sidebar.module_landing_route(frappe.boot.home_shell);
          if (target) frappe.set_route(target);
        }
      }).prependTo(actions);
  }
  $(document).on('app_ready.distributionDetails page-change.distributionDetails', () => queueMicrotask(addBackButton));
  $(addBackButton);

  const refreshTags = frappe.ui.TagEditor.prototype.refresh;
  frappe.ui.TagEditor.prototype.refresh = function (tags) {
    if (this.frm?.doctype === 'Item' && this.tags) this.tags.distribution_tag_hues = productTagHues(tags);
    return refreshTags.call(this, tags);
  };
  const getTag = frappe.ui.Tags.prototype.get_tag;
  frappe.ui.Tags.prototype.get_tag = function (label) {
    const tag = getTag.call(this, label), hues = this.distribution_tag_hues;
    if (hues) {
      if (!hues.has(label)) hues.set(label, tagHue(hues.size));
      tag.addClass('distribution-product-tag').css('--distribution-tag-hue', hues.get(label));
    }
    return tag;
  };
  const getTagsHtml = frappe.views.ListView.prototype.get_tags_html;
  frappe.views.ListView.prototype.get_tags_html = function (tags, limit = null, colored = false) {
    if (this.doctype !== 'Item') return getTagsHtml.call(this, tags, limit, colored);
    const hues = productTagHues(tags);
    const labels = (tags || '').split(',').filter(Boolean);
    return (limit === null ? labels : labels.slice(0, limit)).map(label => {
      const safe = frappe.utils.escape_html(label);
      return `<div class="tag-pill ellipsis distribution-product-tag" title="${safe}" style="--distribution-tag-hue:${hues.get(label)}">${safe}</div>`;
    }).join('');
  };
  const makeItem = frappe.ui.Dock.prototype.make_dock_item;
  frappe.ui.Dock.prototype.make_dock_item = function (entry) {
    return makeItem.call(this, entry)?.attr('data-distribution-module', entry.module || '');
  };
  frappe.utils.get_chart_palette = () => [...palette];
  const chartAppearance = randomPalette => ({
    mode: document.body.dataset.distributionChartMode || 'theme',
    accent: getComputedStyle(document.body).getPropertyValue('--distribution-accent-ink').trim(),
    dark: document.documentElement.dataset.theme === 'dark',
    randomPalette,
  });
  const Chart = frappe.Chart;
  if (Chart) frappe.Chart = class extends Chart {
    constructor(parent, options) {
      const randomPalette = shuffledPalette();
      const appearance = () => chartAppearance(randomPalette);
      const chart = super(parent, {...options, colors:chartColours(options, __, appearance())});
      decorateChartAppearance(chart, options, __, appearance);
      return chart;
    }
  };
  frappe.ui.form.on('Item', {
    refresh(frm) {
      frm.set_df_property('image', 'hidden', 0);
      frm.set_df_property('image', 'label', 'Product image');
      frm.set_df_property('image', 'description', 'Upload a product picture, then save. This picture appears in Image View.');
      const image = frm.fields_dict.image, name = frm.fields_dict.item_name;
      if (image && name) image.$wrapper.insertAfter(name.$wrapper);
    },
  });
})();
