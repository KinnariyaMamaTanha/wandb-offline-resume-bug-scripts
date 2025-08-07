对 wandb，有一个从 21 年开始就没有被官方解决的 bug，即如果同时使用 offline 和 resume 模式，就会出现绘图以及 run 版本信息、log 的错位等问题，见 [issue 2971](https://github.com/wandb/wandb/issues/2971)，[issue 4624](https://github.com/wandb/wandb/issues/4624)，[issue 2423](https://github.com/wandb/wandb/issues/2423)。很不幸的是前几天我遇上了它 😭。由于重跑代价过于昂贵，所以只能手动提取 metrics 并自己绘图了。

由于 wandb 提供了这样一条指令，可以获取 `.wandb` 文件内的信息

```bash
wandb sync --view --verbose *.wandb
```

所以就可以从这里入手来手动提取信息 + 绘图了。在 AI 的辅助下，我写了几个脚本（注释是 AI 帮忙写的，可能有错误），用来一键化执行提取 metric + 绘图的功能，详细情况见 `data_process/*.sh` 中的注释。

主要代码文件及文件夹功能：

- `data` 文件夹：下面存放离线训练时的 `wandb` 文件夹，举个例子：

```txt
data
├── dapo
├── grpo
└── ppo
```

- `exp`文件夹：存储提取出的结果，以及绘制出的图像，按不同的实验分为若干不同的子文件夹，一个子文件夹的典型结构为

```txt
grpo
├── merged_runs
│   └── figs
├── offline-run-20250726_113940-xxxxxxxx
│   └── figs
├── offline-run-20250803_092218-yyyyyyyy
│   └── figs
└── offline-run-20250805_121511-zzzzzzzz
    └── figs
```

- `data_process`：脚本文件