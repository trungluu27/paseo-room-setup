# Hướng dẫn `codex-room-setup`

Tài liệu này giải thích cách bộ setup tạo một phòng ba vai trò (Lead chạy
Claude Code; Supervisor và Peer mỗi vai trò có hai chỗ ngồi: một trên Codex,
một trên Claude Code, dùng chung một bộ chỉ dẫn) và
cách các vai trò phối hợp để hoàn thành một outcome kỹ thuật.

## Bức tranh tổng thể

```text
Paseo provider
    -> ~/.local/bin/codex-room <role>
    -> codex-room-sync <role>
    -> ~/.codex-runtime/<role>/config.toml
    -> Codex với CODEX_HOME riêng
```

Các chỗ ngồi Claude đi theo luồng tương tự trên Claude Code:

```text
Paseo provider claude-supervisor / claude-lead / claude-peer
    -> ~/.local/bin/claude-room <role>
    -> claude-room-sync <role>
    -> ~/.claude-runtime/<role>/{settings.json,CLAUDE.md}
    -> Claude Code với CLAUDE_CONFIG_DIR riêng
```

Đăng nhập Claude cho các chỗ ngồi: mỗi role có login claude.ai riêng trong
`~/.claude-runtime/<role>/.credentials.json`. Đăng nhập một lần cho từng role
trong terminal: `claude-room supervisor auth login`, `claude-room lead auth login`,
`claude-room peer auth login`, rồi khởi động lại các phiên trong Paseo. Không
dùng chung một login: refresh token xoay vòng và Claude Code chỉ khóa việc làm
mới trong cùng một config dir, nên các role dùng chung sẽ tranh nhau khi token
hết hạn và role thua bị hỏng login. Mỗi login sống khoảng 30 ngày;
`scripts/doctor` báo số ngày còn lại và cảnh báo trước 3 ngày. Token
`claude setup-token` vẫn được hỗ trợ nhưng chỉ có quyền inference, role sẽ mất
connector claude.ai. Chi tiết ở mục "Claude seat login" trong README.

Có năm provider:

| Vai trò | Provider | Model mặc định |
| --- | --- | --- |
| Supervisor | `codex-supervisor` | `gpt-6.1-sol` / medium |
| Supervisor | `claude-supervisor` | `claude-opus-5-5` / medium |
| Lead | `claude-lead` | `claude-opus-5-5` / high |
| Peer | `codex-peer` | `gpt-6.1-sol` / medium |
| Peer | `claude-peer` | `claude-sonnet-5-5` / medium (chọn được Opus 5.5 / high) |

Supervisor và Lead nhận Paseo MCP; Peer (cả hai bản) không nhận MCP điều phối.
Chỉ dẫn của Claude Supervisor/Peer được lấy từ `developer_instructions` trong
overlay Codex tương ứng, nên hai bản của cùng một vai trò không lệch nhau. Mọi runtime Claude chặn
subagent native của Claude Code (`Agent`, `Task`, `Workflow`, agent teams,
trigger định kỳ/từ xa) để mọi phân công đi qua Paseo. Claude Code dùng hằng
ngày vẫn đọc `~/.claude` như cũ, không bị ảnh hưởng.

## Ranh giới trách nhiệm

- Human giữ mục tiêu sản phẩm, ưu tiên, chi phí vật chất, tác động bên ngoài,
  và quyết định rủi ro không thể đảo ngược.
- Supervisor quan sát workspace, chuyển nguyên vẹn chỉ thị của Human, và thực
  hiện phục hồi vận hành có giới hạn. Supervisor không trở thành Lead thứ hai.
- Lead giữ quyết định kỹ thuật của một dự án, dependency order, tích hợp,
  kiểm chứng, và quyết định chấp nhận candidate.
- Peer nhận đúng một outcome có giới hạn. Peer có thể triển khai, điều tra,
  đưa ra ý kiến kiến trúc, hoặc kiểm tra candidate trong phạm vi được giao.

Lead chỉ có tối đa một Peer đang ghi vào repository tại một thời điểm. Peer có
thể gửi `REOPEN_REQUEST` khi tiền đề kỹ thuật thất bại,
`DEPENDENCY_REQUEST` khi thiếu prerequisite chưa có owner, hoặc `BLOCKED` khi
không còn bước an toàn trong phạm vi. Mỗi tín hiệu cần nêu bằng chứng, hệ quả,
và quyết định cần có.

Khi một quyết định kiến trúc hoặc candidate có rủi ro đủ lớn, Lead có thể gọi
một Peer mới ở chế độ chỉ đọc để xem đúng candidate hoặc snapshot đã cố định.
Đây vẫn là Peer theo nhiệm vụ, không tạo thêm provider hay cấp bậc mới.

## Cài đặt và sinh runtime

Luồng public duy nhất là `./install` để xem kế hoạch, `./install --apply` để
cài đặt, sau đó operator khởi động Paseo và chạy `./install --verify`. Các
script thấp hơn chỉ dành cho bảo trì có mục tiêu, không phải một đường cài đặt
thay thế.

`home/` là bản mirror của `$HOME`. `./install --apply` cài overlay, chỉ
dẫn chung, workspace protocol, launcher, và cấu hình Paseo. Script không ghi
vào `~/.codex`.

`codex-room-sync` đọc `~/.codex/config.toml` làm base, áp dụng các scalar được
cho phép trong overlay, ghép chỉ dẫn của role, và sinh `config.toml` cùng model
catalog riêng. Nó luôn tắt native Codex agents để Paseo giữ topology ba vai
trò. Auth, skills và plugins được dùng qua symlink; `hooks.json` là tùy chọn
và chỉ được chia sẻ khi có sẵn. Session, log, state và database vẫn tách theo role.

Generator không cần thêm workflow asset để chạy. Nó không khởi tạo, xóa, hay
ghi đè notebook riêng, session, runtime directory, hoặc byte thuộc `~/.codex`
của operator. Những file cũ còn tồn tại được giữ nguyên nhưng không phải là
dependency của runtime mới.

## Khi Codex hết quota: chuyển sang Claude

Một agent Codex dừng vì lý do provider (hết usage limit, quota, rate limit,
hoặc login hết hạn) thì không mang được hội thoại sang Claude, vì hai bên khác
định dạng thread. Thứ còn lại là những gì đã ghi ra đĩa, nên quy trình chuyển
được ghi rõ trong `WORKSPACE_PROTOCOL.md`:

- Peer đang ghi giữ một checkpoint ngắn tại
  `$(git rev-parse --git-path codex-room/progress.md)`, tức là nằm trong thư
  mục Git của worktree, không bao giờ bị commit. Peer cập nhật nó sau mỗi bước
  có ý nghĩa và trước lệnh chạy lâu.
- Lead (luôn chạy Claude) xác nhận Peer cũ đã dừng hẳn, rồi tạo một Peer thay
  thế trên provider còn lại (`codex-peer` ↔ `claude-peer`) trong cùng worktree,
  kèm brief gốc, checkpoint, và ID agent cũ. Peer mới đọc `git status`, diff,
  checkpoint, làm lại bước chưa kiểm chứng, và nhận luôn write scope. Lead báo
  Human provider nào đang gánh việc, vì chi phí chuyển theo.
- Khi Codex có quota trở lại: Peer Claude đang làm dở thì làm cho xong rồi trả
  candidate; brief mới thì Lead giao lại cho `codex-peer`. Chỉ đổi một việc
  đang dở về Codex ở điểm dừng tự nhiên (đã commit một phần, checkpoint vừa
  cập nhật, không có lệnh đang chạy), khi Human yêu cầu hoặc phần còn lại đủ
  dài để chi phí đáng kể, vì mỗi lần đổi đều mất phần suy luận chưa ghi.
  Supervisor đổi lại lúc nào cũng được, nhưng phải dừng `claude-supervisor` và
  gỡ heartbeat của nó trước để mỗi phạm vi chỉ có một Supervisor.
- Lỗi kỹ thuật không phải lý do đổi provider: vẫn đi qua `BLOCKED` hoặc
  `REOPEN_REQUEST`.
- Với Supervisor: Human mở một chat `claude-supervisor` mới. Supervisor mới
  tự tạo heartbeat; Human xóa heartbeat của Supervisor cũ hoặc archive agent
  đó, vì heartbeat Paseo chỉ thuộc về agent đã tạo ra nó.

Code đã làm còn nguyên; agent mới chỉ mất phần suy luận chưa ghi của bước đang
dở. Việc chuyển là chủ động, không tự động, để không đọc nhầm lỗi provider và
để Human luôn biết tài khoản nào đang trả tiền.

## Luồng một candidate

Lead gửi cho Peer outcome quan sát được, dependency, write scope, invariant,
bằng chứng nghiệm thu, và điều kiện cần mở lại quyết định. Peer tự điều tra
trong phạm vi đó, chạy proof phù hợp, rồi trả immutable candidate (commit hoặc
snapshot), base ban đầu, danh sách path, lệnh đã chạy, và rủi ro còn lại.

Lead đọc artifact chính xác và đưa ra quyết định kỹ thuật rõ ràng: chấp nhận
hoặc từ chối, kèm lý do. Test pass, thông báo hoàn thành, và trạng thái
workspace là bằng chứng hỗ trợ; chúng không tự tạo thành acceptance.

Sau khi dispatch, các role chờ event finish, error, attention, hoặc decision.
Không lặp lại truy vấn khi state chưa đổi.

## Các lệnh thường dùng

```bash
# Xem kế hoạch đầy đủ, không ghi filesystem
./install

# Cài đặt đầy đủ với transaction/rollback
./install --apply

# Kiểm tra installed và live provider (daemon phải đang chạy)
./install --verify

# Kiểm tra source, không cần runtime đã cài
./scripts/verify --source

# Chạy test của repository
make test
```

Sau khi thay provider catalog trong `home/.paseo/config.json.template`, chạy
`make test`, `./scripts/verify --source`, `./install --apply`, restart Paseo,
rồi chạy `./install --verify` nếu daemon đang hoạt động. Kiểm tra live provider và
MCP là bước vận hành của operator, không được suy ra chỉ từ test source.

## Sửa ở đâu?

- Đổi model hoặc authority của role: sửa overlay tương ứng
  (`<role>.config.toml` cho Codex, `<role>.claude.json` cho Claude; chỉ dẫn
  của Claude Supervisor/Peer đi theo `<role>.config.toml`).
- Đổi provider, command, hoặc MCP boundary: sửa
  `home/.paseo/config.json.template`.
- Đổi cách ghép config: sửa `home/.local/bin/codex-room-sync` và test boundary
  tương ứng.
- Đổi nguyên tắc phối hợp chung: sửa
  `home/.config/codex-room/workflow/WORKSPACE_PROTOCOL.md`.

Không sửa trực tiếp `~/.codex-runtime/<role>/config.toml`; đó là output được
sinh lại. Không đưa auth, session, log, database, keypair, token, hay private
workspace state vào Git.
