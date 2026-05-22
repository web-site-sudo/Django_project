// static/seller/js/home.js
function getCookie(name) {
  let cookieValue = null;
  if (document.cookie && document.cookie !== '') {
    const cookies = document.cookie.split(';');
    for (let i = 0; i < cookies.length; i++) {
      const cookie = cookies[i].trim();
      if (cookie.substring(0, name.length + 1) === (name + '=')) {
        cookieValue = decodeURIComponent(cookie.substring(name.length + 1));
        break;
      }
    }
  }
  return cookieValue;
}
const csrfToken = getCookie('csrftoken');

// Function to load section content via AJAX
function loadSection(sectionClass, url) {
  const section = document.querySelector(`.${sectionClass}`);
  if (!section) {
    console.error(`Section with class ${sectionClass} not found in the DOM.`);
    return;
  }

  section.innerHTML = '<p>Loading...</p>';

  fetch(url, {
    method: 'GET',
    headers: {
      'X-Requested-With': 'XMLHttpRequest',
    },
  })
    .then(response => {
      if (!response.ok) {
        throw new Error(`HTTP error! status: ${response.status}`);
      }
      return response.json();
    })
    .then(data => {
      if (data.success) {
        section.innerHTML = data.html;
        if (sectionClass === 'order-section') {
          attachFilterListeners('orders');
        } else if (sectionClass === 'product-section') {
          attachFilterListeners('products');
        } else if (sectionClass === 'profile-section') {
          attachProfileListeners();
        }
      } else {
        section.innerHTML = '<p>Error loading data. Please try again.</p>';
        console.error('Error loading section:', data.error);
      }
    })
    .catch(error => {
      section.innerHTML = '<p>Error loading data. Please try again.</p>';
      console.error('Error fetching section:', error);
    });
}

// Function to attach filter event listeners to a section
function attachFilterListeners(target) {
  const filterButtons = document.querySelectorAll(`.filter-btn[data-target="${target}"]`);
  filterButtons.forEach(button => {
    button.addEventListener('click', function () {
      const filterType = this.getAttribute('data-filter');
      const siblingButtons = this.parentElement.querySelectorAll('.filter-btn');
      siblingButtons.forEach(btn => btn.classList.remove('active'));
      this.classList.add('active');
      filterItems(target, filterType);
    });
  });

  // Apply initial filter
  filterItems(target, 'all');
}

// Filter function for orders and products
function filterItems(target, filterType) {
  const items = target === 'orders'
    ? document.querySelectorAll('#orders-table tbody tr')
    : document.querySelectorAll('#products-grid .product-card');
  items.forEach(item => {
    const isBulk = item.getAttribute('data-bulk') === 'true';
    if (filterType === 'all') {
      item.style.display = '';
    } else if (filterType === 'bulk' && isBulk) {
      item.style.display = '';
    } else if (filterType === 'regular' && !isBulk) {
      item.style.display = '';
    } else {
      item.style.display = 'none';
    }
  });
}














document.addEventListener('DOMContentLoaded', function () {
  // Remove any lingering backdrops on page load
  removeBackdrop();

  const sidebarLinks = document.querySelectorAll('.sidebar-menu a[data-section]');
  const sections = document.querySelectorAll('.order-section, .scheduled-streams-section, .live-streams-section, .ended-streams-section, .product-section, .profile-section');

  // Function to hide all sections
  function hideAllSections() {
    sections.forEach(section => {
      section.style.display = 'none';
    });
  }

  // Sidebar section toggle with AJAX loading
  sidebarLinks.forEach(link => {
    link.addEventListener('click', function (e) {
      e.preventDefault();

      // Remove active class from all links
      sidebarLinks.forEach(l => l.classList.remove('active'));
      // Add active class to the clicked link
      this.classList.add('active');

      // Hide all sections
      hideAllSections();

      // Show the corresponding section and load its content
      const sectionClass = this.getAttribute('data-section');
      if (!sectionUrls) {
        console.error('sectionUrls is not defined. Ensure it is set in home.html before home.js loads.');
        return;
      }
      const url = sectionUrls[sectionClass];
      if (!url) {
        console.error(`No URL found for section: ${sectionClass}`);
        return;
      }
      const targetSection = document.querySelector(`.${sectionClass}`);
      if (targetSection) {
        targetSection.style.display = 'block';
        loadSection(sectionClass, url);
      }
    });
  });

  // Load the default section ("Orders") on page load
  const defaultLink = document.querySelector('.sidebar-menu a.active');
  if (defaultLink) {
    const sectionClass = defaultLink.getAttribute('data-section');
    if (!sectionUrls) {
      console.error('sectionUrls is not defined. Ensure it is set in home.html before home.js loads.');
    } else {
      const url = sectionUrls[sectionClass];
      if (!url) {
        console.error(`No URL found for section: ${sectionClass}`);
      } else {
        const targetSection = document.querySelector(`.${sectionClass}`);
        if (targetSection) {
          targetSection.style.display = 'block';
          loadSection(sectionClass, url);
        }
      }
    }
  }

  // Stop Live Stream
  window.stopLive = function (streamId) {
    fetch(`/seller/stop_live/${streamId}/`, {
      method: 'POST',
      headers: {
        'Content-Type': 'application/json',
        'X-CSRFToken': csrfToken,
        'X-Requested-With': 'XMLHttpRequest',
      },
      body: JSON.stringify({})
    })
      .then(response => response.json())
      .then(data => {
        if (data.redirect_url) {
          window.location.href = data.redirect_url;
        } else {
          window.location.href = '/seller/';
        }
      })
      .catch(error => {
        console.error('Error stopping live:', error);
        window.location.href = '/seller/';
      });
  };

  // Open Update Modal
  window.openUpdateModal = function (itemId) {
    const modal = new bootstrap.Modal(document.getElementById('updateStatusModal'));
    const modalBody = document.querySelector('#updateStatusModal .modal-body');

    fetch(`/seller/update_item_status/${itemId}/`, {
      method: 'GET',
      headers: {
        'X-Requested-With': 'XMLHttpRequest',
      },
    })
      .then(response => response.text())
      .then(html => {
        modalBody.innerHTML = html;
        modal.show();
      })
      .catch(error => {
        console.error('Error fetching form:', error);
        modalBody.innerHTML = '<p>Error loading form. Please try again.</p>';
        modal.show();
      });

    // Ensure backdrop is removed when modal is hidden
    document.getElementById('updateStatusModal').addEventListener('hidden.bs.modal', function () {
      removeBackdrop();
    });
  };

  // Submit Update Status Form
  document.getElementById('submitStatusForm').addEventListener('click', function () {
    const form = document.querySelector('#updateStatusModal form');
    const itemId = form.action.split('/').slice(-2)[0];
    const formData = new FormData(form);

    fetch(form.action, {
      method: 'POST',
      body: formData,
      headers: {
        'X-CSRFToken': getCookie('csrftoken'),
        'X-Requested-With': 'XMLHttpRequest',
      },
    })
      .then(response => response.json())
      .then(data => {
        if (data.success) {
          const statusCell = document.querySelector(`tr[data-item-id="${itemId}"] td:nth-child(7)`);
          const updateButton = document.querySelector(`tr[data-item-id="${itemId}"] .update-status-btn`);

          if (statusCell) {
            statusCell.textContent = data.new_status;
          }
          if (data.new_status === 'Cancelled') {
            updateButton.disabled = true;
            updateButton.textContent = 'Cancelled';
            updateButton.classList.add('btn-cancelled');
            updateButton.removeAttribute('onclick');
          }
          const modal = bootstrap.Modal.getInstance(document.getElementById('updateStatusModal'));
          modal.hide();
          if (sectionUrls && sectionUrls['order-section']) {
            loadSection('order-section', sectionUrls['order-section']);
          } else {
            console.error('sectionUrls["order-section"] is not defined.');
          }
        } else {
          alert('Error updating status: ' + (data.error || 'Unknown error'));
        }
      })
      .catch(error => {
        console.error('Error submitting form:', error);
        alert('Error processing your request. Please try again.');
      });
  });

  // Open Add Product Modal
  window.openAddProductModal = function () {
    const modal = new bootstrap.Modal(document.getElementById('addProductModal'));
    const modalBody = document.querySelector('#addProductModal .modal-body');

    if (!sectionUrls || !sectionUrls['add-product']) {
      console.error('sectionUrls["add-product"] is not defined.');
      modalBody.innerHTML = '<p>Error: Unable to load form due to missing URL configuration.</p>';
      modal.show();
      return;
    }

    fetch(sectionUrls['add-product'], {
      method: 'GET',
      headers: {
        'X-Requested-With': 'XMLHttpRequest',
      },
    })
      .then(response => response.text())
      .then(html => {
        modalBody.innerHTML = html;
        modal.show();
      })
      .catch(error => {
        console.error('Error fetching form:', error);
        modalBody.innerHTML = '<p>Error loading form. Please try again.</p>';
        modal.show();
      });

    // Ensure backdrop is removed when modal is hidden
    document.getElementById('addProductModal').addEventListener('hidden.bs.modal', function () {
      removeBackdrop();
    });
  };

  // Submit Add Product Form
  document.getElementById('submitAddProductForm').addEventListener('click', function () {
    const form = document.querySelector('#addProductModal form');
    const formData = new FormData(form);

    if (!sectionUrls || !sectionUrls['add-product']) {
      console.error('sectionUrls["add-product"] is not defined.');
      alert('Error: Unable to submit form due to missing URL configuration.');
      return;
    }

    fetch(sectionUrls['add-product'], {
      method: 'POST',
      body: formData,
      headers: {
        'X-CSRFToken': getCookie('csrftoken'),
        'X-Requested-With': 'XMLHttpRequest',
      },
    })
      .then(response => response.json())
      .then(data => {
        if (data.success) {
          alert('Product added successfully!');
          const modal = bootstrap.Modal.getInstance(document.getElementById('addProductModal'));
          modal.hide();
          if (sectionUrls && sectionUrls['product-section']) {
            loadSection('product-section', sectionUrls['product-section']);
          } else {
            console.error('sectionUrls["product-section"] is not defined.');
          }
        } else {
          alert('Error adding product: ' + (data.error || 'Unknown error'));
        }
      })
      .catch(error => {
        console.error('Error submitting form:', error);
        alert('Error submitting form. Please try again.');
      });
  });

  // Open Update Product Modal
  window.openUpdateProductModal = function (productId) {
    const modal = new bootstrap.Modal(document.getElementById('updateProductModal'));
    const modalBody = document.querySelector('#updateProductModal .modal-body');

    fetch(`/seller/update_product/${productId}/`, {
      method: 'GET',
      headers: {
        'X-Requested-With': 'XMLHttpRequest',
      },
    })
      .then(response => response.text())
      .then(html => {
        modalBody.innerHTML = html;
        modal.show();
      })
      .catch(error => {
        console.error('Error fetching form:', error);
        modalBody.innerHTML = '<p>Error loading form. Please try again.</p>';
        modal.show();
      });

    // Ensure backdrop is removed when modal is hidden
    document.getElementById('updateProductModal').addEventListener('hidden.bs.modal', function () {
      removeBackdrop();
    });
  };

  // Submit Update Product Form
  document.getElementById('submitUpdateProductForm').addEventListener('click', function () {
    const form = document.querySelector('#updateProductModal form');
    const formData = new FormData(form);

    fetch(form.action, {
      method: 'POST',
      body: formData,
      headers: {
        'X-CSRFToken': getCookie('csrftoken'),
        'X-Requested-With': 'XMLHttpRequest',
      },
    })
      .then(response => response.json())
      .then(data => {
        if (data.success) {
          alert('Product updated successfully!');
          const modal = bootstrap.Modal.getInstance(document.getElementById('updateProductModal'));
          modal.hide();
          if (sectionUrls && sectionUrls['product-section']) {
            loadSection('product-section', sectionUrls['product-section']);
          } else {
            console.error('sectionUrls["product-section"] is not defined.');
          }
        } else {
          alert('Error updating product: ' + (data.error || 'Unknown error'));
        }
      })
      .catch(error => {
        console.error('Error submitting form:', error);
        alert('Error submitting form. Please try again.');
      });
  });
});