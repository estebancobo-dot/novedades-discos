class WheelHold {
  constructor(host) {
    this.host = host;
    this._timerId = null;
    this._topFrameId = null;
    this.active = () => this._timerId !== null;
    this.checkTop = () => {
      const win = this.host.getWindow();
      if (win === null || !this.active() || this._topFrameId !== null || !this.host.atTop()) {
        return;
      }
      this._topFrameId = win.requestAnimationFrame(() => {
        this._topFrameId = win.requestAnimationFrame(() => {
          this._topFrameId = null;
          if (this.active() && this.host.atTop()) this._finish();
        });
      });
    };
    this.end = () => {
      var _a;
      if (this._timerId === null) return;
      (_a = this.host.getWindow()) == null ? void 0 : _a.clearTimeout(this._timerId);
      this._timerId = null;
    };
    this.listen = (target) => {
      const onWheel = () => {
        const win = this.host.getWindow();
        if (win === null) return;
        this.end();
        this._timerId = win.setTimeout(this._finish, 150);
        this.checkTop();
      };
      target.addEventListener("wheel", onWheel, { passive: true });
      return () => {
        var _a;
        target.removeEventListener("wheel", onWheel);
        this.end();
        if (this._topFrameId !== null) {
          (_a = this.host.getWindow()) == null ? void 0 : _a.cancelAnimationFrame(this._topFrameId);
          this._topFrameId = null;
        }
      };
    };
    this._finish = () => {
      this.end();
      this.host.onEnded();
    };
  }
}
export {
  WheelHold
};
