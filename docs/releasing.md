# 发布 Framecap

版本号以 `debian/changelog` 首条记录为准。软件包使用 `0.1` 这样的版本，Git 标签加上 `v` 前缀。

1. 更新 `debian/changelog`，同步 README 中的版本、安装命令和下载地址。将改动合入 `main`。
2. 等待 [GitHub Actions](https://github.com/Huanfiy/framecap/actions/workflows/ci.yml) 构建安装包，并在 Ubuntu 24.04 隔离桌面完成安装、录制、复制与解码测试。下载构建产物，在 GNOME X11 上复查选区位置、角标及成片画面。
3. 确认本地 `HEAD` 是已通过测试的 `origin/main`。创建附注标签，编辑器中填写面向用户的发布说明，GitHub Release 会直接使用这段文字。

   ```sh
   git fetch origin main --tags
   tag="v$(dpkg-parsechangelog -S Version)"
   test "$(git rev-parse HEAD)" = "$(git rev-parse origin/main)" &&
     git tag -a "$tag" &&
     git push origin "refs/tags/$tag"
   ```

4. 标签触发同一套构建和测试。只有标签匹配软件包版本、测试通过且产物校验成功后，工作流才会发布 `.deb` 和 `SHA256SUMS`。下载两个附件到同一目录，运行 `sha256sum -c SHA256SUMS`，再确认 README 的下载链接可用。
