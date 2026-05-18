/* dailyReportTab() — Alpine 3 component for the Daily Report view.
 *
 * Fetches /api/dashboard/daily-report for a given date, groups results by
 * intent, and renders article match cards in the dashboard's dark theme.
 *
 * Auth: X-Dashboard-Token header (localStorage); same pattern as other tabs.
 */

function dailyReportTab() {
  return {
    // ── State ──────────────────────────────────────────────
    date: new Date().toISOString().slice(0, 10), // YYYY-MM-DD, default today
    report: null,
    loading: false,
    error: '',
    _initialized: false,

    // ── Lifecycle ──────────────────────────────────────────
    async init() {
      const maybeLoad = async () => {
        if (window.location.hash.startsWith('#daily-report') && !this._initialized) {
          this._initialized = true;
          await this.fetchReport();
        }
      };
      window.addEventListener('hashchange', maybeLoad);
      await maybeLoad();
    },

    // ── HTTP ───────────────────────────────────────────────
    _token() {
      try { return localStorage.getItem('sembr_dashboard_token') || ''; }
      catch (_) { return ''; }
    },

    async fetchReport() {
      this.loading = true;
      this.error = '';
      this.report = null;
      try {
        const params = new URLSearchParams();
        if (this.date) params.set('date', this.date);
        const headers = {};
        const t = this._token();
        if (t) headers['X-Dashboard-Token'] = t;
        const res = await fetch('/api/dashboard/daily-report?' + params.toString(), { headers });
        if (res.status === 401) {
          window.location.href = '/dashboard/login.html';
          return;
        }
        if (!res.ok) {
          const body = await res.text().catch(() => '');
          throw new Error('HTTP ' + res.status + ' ' + body);
        }
        this.report = await res.json();
      } catch (e) {
        this.error = '加载失败: ' + e.message;
        console.error('daily-report fetch failed', e);
      } finally {
        this.loading = false;
      }
    },

    onDateChange() {
      this.fetchReport();
    },

    // ── Helpers ────────────────────────────────────────────
    truncate(text, max) {
      if (!text) return '';
      return text.length > max ? text.slice(0, max) + '…' : text;
    },

    scoreBadge(score) {
      if (score === null || score === undefined) return '';
      return (score * 100).toFixed(0) + '%';
    },
  };
}
