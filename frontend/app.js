// Ganti ini kalau API kamu tidak jalan di localhost:8080
const API_URL = "http://localhost:8080";

const form = document.getElementById("userForm");
const userIdInput = document.getElementById("userId");
const nameInput = document.getElementById("name");
const emailInput = document.getElementById("email");
const photoInput = document.getElementById("photo");
const submitBtn = document.getElementById("submitBtn");
const cancelBtn = document.getElementById("cancelBtn");
const messageEl = document.getElementById("message");
const tableBody = document.getElementById("userTableBody");

function showMessage(text, isError = false) {
  messageEl.textContent = text;
  messageEl.className = isError ? "error" : "success";
  setTimeout(() => (messageEl.textContent = ""), 4000);
}

async function loadUsers() {
  try {
    const res = await fetch(`${API_URL}/users`);
    const users = await res.json();
    tableBody.innerHTML = "";
    users.forEach((u) => {
      const tr = document.createElement("tr");
      tr.innerHTML = `
        <td>${
          u.photo_url
            ? `<img src="${u.photo_url}" class="avatar" alt="${u.name}">`
            : `<div class="avatar placeholder">?</div>`
        }</td>
        <td>${u.name}</td>
        <td>${u.email}</td>
        <td>
          <button class="btn-small" onclick="editUser('${u.id}')">Edit</button>
          <button class="btn-small btn-danger" onclick="deleteUser('${u.id}')">Hapus</button>
        </td>
      `;
      tableBody.appendChild(tr);
    });
  } catch (err) {
    showMessage("Gagal memuat data pengguna. Pastikan backend sudah jalan.", true);
  }
}

form.addEventListener("submit", async (e) => {
  e.preventDefault();

  const formData = new FormData();
  formData.append("name", nameInput.value);
  formData.append("email", emailInput.value);
  if (photoInput.files[0]) {
    formData.append("photo", photoInput.files[0]);
  }

  const id = userIdInput.value;
  const url = id ? `${API_URL}/users/${id}` : `${API_URL}/users`;
  const method = id ? "PUT" : "POST";

  try {
    const res = await fetch(url, { method, body: formData });
    const data = await res.json();
    if (!res.ok) throw new Error(data.detail || "Terjadi kesalahan");

    showMessage(id ? "Pengguna berhasil diperbarui" : "Pengguna berhasil ditambahkan");
    resetForm();
    loadUsers();
  } catch (err) {
    showMessage(err.message, true);
  }
});

async function editUser(id) {
  const res = await fetch(`${API_URL}/users/${id}`);
  const user = await res.json();
  userIdInput.value = user.id;
  nameInput.value = user.name;
  emailInput.value = user.email;
  submitBtn.textContent = "Perbarui Pengguna";
  cancelBtn.style.display = "inline-block";
  window.scrollTo({ top: 0, behavior: "smooth" });
}

async function deleteUser(id) {
  if (!confirm("Yakin ingin menghapus pengguna ini?")) return;
  try {
    const res = await fetch(`${API_URL}/users/${id}`, { method: "DELETE" });
    if (!res.ok) {
      const data = await res.json();
      throw new Error(data.detail || "Gagal menghapus pengguna");
    }
    showMessage("Pengguna berhasil dihapus");
    loadUsers();
  } catch (err) {
    showMessage(err.message, true);
  }
}

function resetForm() {
  form.reset();
  userIdInput.value = "";
  submitBtn.textContent = "Tambah Pengguna";
  cancelBtn.style.display = "none";
}

cancelBtn.addEventListener("click", resetForm);

loadUsers();
