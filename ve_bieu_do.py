import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
from matplotlib.patches import FancyBboxPatch

# 1. Sơ đồ quy trình
fig, ax = plt.subplots(figsize=(7, 7)); ax.axis("off"); ax.set_xlim(0, 10); ax.set_ylim(0, 12)
steps = ["Dựng lab DVRA bằng Docker (commit d32d099)",
         "Chạy test_api.py trên bản lỗi (3 lần)",
         "Phân tích mã và vá 5 lỗ hổng",
         "Đối chiếu mã đã sửa bằng git diff",
         "Dựng lại lab với database mới",
         "Chạy test_api.py trên bản vá (3 lần)",
         "So sánh số lỗi, thời gian, độ ổn định"]
for i, s in enumerate(steps):
    y = 10.8 - i * 1.65
    ax.add_patch(FancyBboxPatch((1, y), 8, 0.9, boxstyle="round,pad=0.08", fc="#e8f0fe", ec="#1a56a8"))
    ax.text(5, y + 0.45, s, ha="center", va="center", fontsize=11)
    if i < len(steps) - 1:
        ax.annotate("", xy=(5, y - 0.68), xytext=(5, y - 0.1), arrowprops=dict(arrowstyle="->", color="#333"))
fig.savefig("so_do_quy_trinh.png", dpi=200, bbox_inches="tight"); plt.close(fig)

# 2. Số lỗ hổng phát hiện theo nhóm
nhom = ["API1\nBOLA", "API2\nXác thực", "API3\nMass assign.", "API4\nRate limit", "API5\nBFLA"]
x = range(len(nhom))
fig, ax = plt.subplots(figsize=(7, 4))
for off, vals, ten, mau in [(-0.2, [1]*5, "Bản lỗi", "#c0392b"), (0.2, [0]*5, "Bản vá", "#1e8449")]:
    b = ax.bar([i + off for i in x], vals, 0.4, label=ten, color=mau)
    ax.bar_label(b)
ax.set_xticks(list(x), nhom); ax.set_yticks([0, 1]); ax.set_ylim(0, 1.3)
ax.set_ylabel("Số lỗ hổng phát hiện"); ax.legend(ncol=2)
fig.savefig("lo_hong_truoc_sau.png", dpi=200, bbox_inches="tight"); plt.close(fig)

# 3. Thời gian chạy
fig, ax = plt.subplots(figsize=(7, 4))
for off, vals, ten, mau in [(-0.2, [4.64, 4.64, 4.52], "Bản lỗi", "#c0392b"), (0.2, [2.17, 2.22, 2.14], "Bản vá", "#1e8449")]:
    b = ax.bar([i + off for i in range(3)], vals, 0.4, label=ten, color=mau)
    ax.bar_label(b, labels=[f"{v:.2f}".replace(".", ",") for v in vals])
ax.set_xticks(range(3), ["Lần 1", "Lần 2", "Lần 3"]); ax.set_ylim(0, 5.8)
ax.set_ylabel("Thời gian (giây)"); ax.legend(ncol=2)
fig.savefig("thoi_gian_chay.png", dpi=200, bbox_inches="tight"); plt.close(fig)
