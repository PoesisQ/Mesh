# 兼容旧版手动交接

这套「Mesh · 网页交接」保留给已经使用早期手动流程的设备。`popup.js` 是交互入口，`worker32.js`、`courier32.js`、`site32.js`、`vault.js` 负责旧任务的协调、网站页面操作和本地状态。

新安装请选择 [web-control](../web-control/README.md) 中的「Mesh · 官网执行」。同一条任务只交给一套扩展处理。手动记录本身不会触发自动评审，恢复旧任务前先看原网站是否已经收到。
