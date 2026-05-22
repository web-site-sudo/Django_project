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
  if (!cookieValue) {
    const metaTag = document.querySelector('meta[name="csrf-token"]');
    if (metaTag) {
      cookieValue = metaTag.getAttribute('content');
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
        throw new Error(`HTTP error! status: ${response.status} for URL: ${url}`);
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
          if (section.querySelector('.update-location-form')) {
            attachLocationFormSubmitListener();
            attachMapListener();
          }
          if (section.querySelector('.update-profile-form')) {
            attachProfileFormSubmitListener();
          }
        } else if (sectionClass === 'bank-accounts-section') {
          attachBackToHomeListener();
        } else if (sectionClass === 'add-price-section') {
          attachPriceFormSubmitListener();
        }
      } else {
        section.innerHTML = '<p>Error loading data: ' + (data.error || 'Unknown error') + '</p>';
        console.error(`Error loading section ${sectionClass}:`, data.error);
      }
    })
    .catch(error => {
      section.innerHTML = '<p>Error loading data. Please try again.</p>';
      console.error(`Error fetching section ${sectionClass} from ${url}:`, error);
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

// Function to attach event listeners for profile section buttons
function attachProfileListeners() {
  const updateLocationBtn = document.getElementById('updateLocationBtn');
  const updateProfileBtn = document.getElementById('updateProfileBtn');

  if (updateLocationBtn) {
    updateLocationBtn.addEventListener('click', function () {
      loadSection('profile-section', sectionUrls['update-location']);
    });
  }

  if (updateProfileBtn) {
    updateProfileBtn.addEventListener('click', function () {
      loadSection('profile-section', sectionUrls['update-profile']);
    });
  }
}

// Function to attach event listener for profile form submission
function attachProfileFormSubmitListener() {
  const form = document.getElementById('updateProfileForm');
  const submitBtn = document.getElementById('submitUpdateProfileForm');
  const cancelBtn = document.getElementById('cancelUpdateProfile');

  if (!form || !submitBtn || !cancelBtn) {
    console.error('Profile form or buttons not found in the DOM');
    return;
  }

  submitBtn.addEventListener('click', function () {
    const errorElements = form.querySelectorAll('.invalid-feedback');
    errorElements.forEach(element => element.remove());

    const formData = new FormData();
    formData.append('first_name', document.getElementById('id_first_name').value);
    formData.append('last_name', document.getElementById('id_last_name').value);
    formData.append('business_name', document.getElementById('id_business_name').value);
    formData.append('email', document.getElementById('id_email').value);
    formData.append('phone_number', document.getElementById('id_phone_number').value);
    const profilePhotoInput = document.getElementById('id_profile_photo');
    if (profilePhotoInput.files.length > 0) {
      formData.append('profile_photo', profilePhotoInput.files[0]);
    }

    fetch(sectionUrls['update-profile'], {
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
          alert(data.message);
          loadSection('profile-section', sectionUrls['profile-section']);
        } else {
          if (data.errors) {
            for (const [field, errors] of Object.entries(data.errors)) {
              const fieldElement = document.getElementById(`id_${field}`);
              if (fieldElement) {
                const errorDiv = document.createElement('div');
                errorDiv.className = 'invalid-feedback d-block';
                errorDiv.innerHTML = errors.join('<br>');
                fieldElement.parentNode.appendChild(errorDiv);
              }
            }
          } else {
            alert('Error updating profile: ' + (data.error || 'Unknown error'));
          }
        }
      })
      .catch(error => {
        console.error('Error submitting profile form:', error);
        alert('Error submitting form. Please try again.');
      });
  });

  cancelBtn.addEventListener('click', function () {
    loadSection('profile-section', sectionUrls['profile-section']);
  });
}

// Function to attach event listener for location form submission
function attachLocationFormSubmitListener() {
  const form = document.getElementById('updateLocationForm');
  const submitBtn = document.getElementById('submitUpdateLocationForm');
  const cancelBtn = document.getElementById('cancelUpdateLocation');

  if (!form || !submitBtn || !cancelBtn) {
    console.error('Location form or buttons not found in the DOM');
    return;
  }

  submitBtn.addEventListener('click', function () {
    const errorElements = form.querySelectorAll('.invalid-feedback');
    errorElements.forEach(element => element.remove());

    const formData = new FormData();
    formData.append('latitude', document.getElementById('mapLatitude').value);
    formData.append('longitude', document.getElementById('mapLongitude').value);
    formData.append('street_address', document.getElementById('id_street_address').value);
    formData.append('city', document.getElementById('id_city').value);
    formData.append('state', document.getElementById('id_state').value);
    formData.append('country', document.getElementById('id_country').value);
    formData.append('postal_code', document.getElementById('id_postal_code').value);

    fetch(sectionUrls['update-location'], {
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
          
          loadSection('profile-section', sectionUrls['profile-section']);
        } else {
          if (data.errors) {
            for (const [field, errors] of Object.entries(data.errors)) {
              const fieldElement = document.getElementById(`id_${field}`);
              if (fieldElement) {
                const errorDiv = document.createElement('div');
                errorDiv.className = 'invalid-feedback d-block';
                errorDiv.innerHTML = errors.join('<br>');
                fieldElement.parentNode.appendChild(errorDiv);
              }
            }
          } else {
            alert('Error updating location: ' + (data.error || 'Unknown error'));
          }
        }
      })
      .catch(error => {
        console.error('Error submitting location form:', error);
        alert('Error submitting form. Please try again.');
      });
  });

  cancelBtn.addEventListener('click', function () {
    loadSection('profile-section', sectionUrls['profile-section']);
  });
}

// Function to attach map functionality
function attachMapListener() {
  if (typeof L === 'undefined') {
    console.error('Leaflet library (L) is not defined. Ensure Leaflet is included.');
    return;
  }

  const mapElement = document.getElementById('map');
  if (!mapElement) {
    console.error('Map element not found in the DOM');
    return;
  }

  initMap();

  const lat = document.getElementById('id_latitude').value;
  const lng = document.getElementById('id_longitude').value;
  if (lat && lng) {
    window.mapInstance.setView([lat, lng], 12);
    window.markerInstance.setLatLng([lat, lng]);
    updateLocationDisplay({ lat: parseFloat(lat), lng: parseFloat(lng) });
  }

  const postalCodeInput = document.getElementById('id_postal_code');
  const streetAddressInput = document.getElementById('id_street_address');
  const cityInput = document.getElementById('id_city');
  const stateInput = document.getElementById('id_state');
  const countryInput = document.getElementById('id_country');
  const latitudeInput = document.getElementById('id_latitude');
  const longitudeInput = document.getElementById('id_longitude');
  const loadingIndicator = document.getElementById('postalLoading');
  const errorMessage = document.getElementById('postalError');

  if (postalCodeInput && streetAddressInput && cityInput && stateInput && countryInput && latitudeInput && longitudeInput && loadingIndicator && errorMessage) {
    async function fetchAddressFromPostalCode(postalCode, countryCode = 'IN') {
      const url = `https://nominatim.openstreetmap.org/search?q=${encodeURIComponent(postalCode)}&format=json&addressdetails=1&countrycodes=${countryCode}&limit=1`;
      try {
        loadingIndicator.style.display = 'block';
        errorMessage.style.display = 'none';
        const response = await fetch(url);
        const data = await response.json();
        loadingIndicator.style.display = 'none';

        if (data.length > 0 && data[0].address) {
          const address = data[0].address;
          return {
            street: address.road || address.street || address.neighbourhood || '',
            city: address.city || address.town || address.village || address.county || '',
            state: address.state || '',
            country: address.country || '',
            postalCode: address.postcode || postalCode,
            latitude: data[0].lat,
            longitude: data[0].lon
          };
        }
        return null;
      } catch (error) {
        console.error('Error fetching address:', error);
        loadingIndicator.style.display = 'none';
        errorMessage.style.display = 'block';
        return null;
      }
    }

    function debounce(func, wait) {
      let timeout;
      return function (...args) {
        clearTimeout(timeout);
        timeout = setTimeout(() => func.apply(this, args), wait);
      };
    }

    const debouncedFetchAddress = debounce(async (postalCode) => {
      if (postalCode.length === 6) {
        const address = await fetchAddressFromPostalCode(postalCode);
        if (address) {
          streetAddressInput.value = address.street || '';
          cityInput.value = address.city || '';
          stateInput.value = address.state || '';
          countryInput.value = address.country || '';
          latitudeInput.value = address.latitude || '';
          longitudeInput.value = address.longitude || '';
          errorMessage.style.display = 'none';
          if (address.latitude && address.longitude) {
            window.mapInstance.setView([address.latitude, address.longitude], 12);
            window.markerInstance.setLatLng([address.latitude, address.longitude]);
            updateLocationDisplay({ lat: address.latitude, lng: address.longitude });
          }
        } else {
          streetAddressInput.value = '';
          cityInput.value = '';
          stateInput.value = '';
          countryInput.value = '';
          latitudeInput.value = '';
          longitudeInput.value = '';
          errorMessage.style.display = 'block';
        }
      } else {
        errorMessage.style.display = 'none';
      }
    }, 500);

    postalCodeInput.addEventListener('input', (e) => {
      debouncedFetchAddress(e.target.value);
    });

    [streetAddressInput, cityInput, stateInput, countryInput].forEach(input => {
      input.addEventListener('focus', () => {
        errorMessage.style.display = 'none';
      });
    });
  }
}

// Map initialization
function initMap() {
  const defaultLocation = { lat: 20.5937, lng: 78.9629 };
  window.mapInstance = L.map('map').setView([defaultLocation.lat, defaultLocation.lng], 5);

  L.tileLayer('https://{s}.tile.openstreetmap.org/{z}/{x}/{y}.png', {
    attribution: '© <a href="https://www.openstreetmap.org/copyright">OpenStreetMap</a> contributors'
  }).addTo(window.mapInstance);

  delete L.Icon.Default.prototype._getIconUrl;
  L.Icon.Default.mergeOptions({
    iconRetinaUrl: '/static/leaflet/images/marker-icon-2x.png',
    iconUrl: '/static/leaflet/images/marker-icon.png',
    shadowUrl: '/static/leaflet/images/marker-shadow.png'
  });

  window.markerInstance = L.marker([defaultLocation.lat, defaultLocation.lng], { draggable: true }).addTo(window.mapInstance);

  setTimeout(() => {
    window.mapInstance.invalidateSize();
  }, 100);

  if (navigator.geolocation) {
    navigator.geolocation.getCurrentPosition(
      (position) => {
        const userLocation = { lat: position.coords.latitude, lng: position.coords.longitude };
        window.mapInstance.setView([userLocation.lat, userLocation.lng], 12);
        window.markerInstance.setLatLng([userLocation.lat, userLocation.lng]);
        updateLocationDisplay(userLocation);
      },
      () => {
        updateLocationDisplay(defaultLocation);
      }
    );
  } else {
    updateLocationDisplay(defaultLocation);
  }

  window.mapInstance.on('click', (event) => {
    const location = { lat: event.latlng.lat, lng: event.latlng.lng };
    window.markerInstance.setLatLng([location.lat, location.lng]);
    updateLocationDisplay(location);
  });

  window.markerInstance.on('dragend', () => {
    const location = { lat: window.markerInstance.getLatLng().lat, lng: window.markerInstance.getLatLng().lng };
    updateLocationDisplay(location);
  });
}

function updateLocationDisplay(location) {
  const selectedLocationElement = document.getElementById('selectedLocation');
  const mapLatitudeElement = document.getElementById('mapLatitude');
  const mapLongitudeElement = document.getElementById('mapLongitude');
  const latitudeInput = document.getElementById('id_latitude');
  const longitudeInput = document.getElementById('id_longitude');

  if (selectedLocationElement) {
    selectedLocationElement.textContent = `Lat: ${location.lat.toFixed(4)}, Lng: ${location.lng.toFixed(4)}`;
  }
  if (mapLatitudeElement) mapLatitudeElement.value = location.lat;
  if (mapLongitudeElement) mapLongitudeElement.value = location.lng;
  if (latitudeInput) latitudeInput.value = location.lat;
  if (longitudeInput) longitudeInput.value = location.lng;
}

// Remove modal backdrop
function removeBackdrop() {
  const backdrops = document.querySelectorAll('.modal-backdrop');
  backdrops.forEach(backdrop => backdrop.remove());
  document.body.classList.remove('modal-open');
  document.body.style = '';
}

// Function to attach back-to-home link listener
function attachBackToHomeListener() {
  const backToHomeLink = document.querySelector('.back-to-home');
  if (backToHomeLink) {
    backToHomeLink.addEventListener('click', function (e) {
      e.preventDefault();
      const sidebarLinks = document.querySelectorAll('.sidebar-menu a[data-section]');
      const sections = document.querySelectorAll('.order-section, .scheduled-streams-section, .live-streams-section, .ended-streams-section, .product-section, .profile-section, .bank-accounts-section, .add-price-section');
      sections.forEach(section => section.style.display = 'none');
      sidebarLinks.forEach(link => link.classList.remove('active'));
      const ordersLink = document.querySelector('.sidebar-menu a[data-section="order-section"]');
      if (ordersLink) {
        ordersLink.classList.add('active');
        const orderSection = document.querySelector('.order-section');
        if (orderSection) {
          orderSection.style.display = 'block';
          loadSection('order-section', sectionUrls['order-section']);
        }
      }
    });
  }
}

// Function to attach event listener for price form submission
function attachPriceFormSubmitListener() {
  const form = document.getElementById('managePricesForm');
  const submitBtn = document.querySelector('.save-prices-btn');

  if (!form || !submitBtn) {
    console.error('Price form or submit button not found in the DOM');
    return;
  }

  submitBtn.addEventListener('click', function (e) {
    e.preventDefault();
    const errorElements = form.querySelectorAll('.invalid-feedback');
    errorElements.forEach(element => element.remove());

    const formData = new FormData(form);
    fetch(sectionUrls['add-price-section'], {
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
          
          loadSection('add-price-section', sectionUrls['add-price-section']);
        } else {
          if (data.errors) {
            for (const [field, errors] of Object.entries(data.errors)) {
              const fieldElement = document.getElementById(`id_${field}`);
              if (fieldElement) {
                const errorDiv = document.createElement('div');
                errorDiv.className = 'invalid-feedback d-block';
                errorDiv.innerHTML = errors.join('<br>');
                fieldElement.parentNode.appendChild(errorDiv);
              }
            }
          } else {
            alert('Error updating prices: ' + (data.error || 'Unknown error'));
          }
        }
      })
      .catch(error => {
        console.error('Error submitting price form:', error);
        alert('Error submitting form. Please try again.');
      });
  });
}

document.addEventListener('DOMContentLoaded', function () {
  removeBackdrop();

  const sidebarLinks = document.querySelectorAll('.sidebar-menu a[data-section]');
  const sections = document.querySelectorAll('.order-section, .scheduled-streams-section, .live-streams-section, .ended-streams-section, .product-section, .profile-section, .bank-accounts-section, .add-price-section');

  function hideAllSections() {
    sections.forEach(section => section.style.display = 'none');
  }

  sidebarLinks.forEach(link => {
    link.addEventListener('click', function (e) {
      e.preventDefault();
      sidebarLinks.forEach(l => l.classList.remove('active'));
      this.classList.add('active');
      hideAllSections();

      const sectionClass = this.getAttribute('data-section');
      if (!sectionUrls) {
        console.error('sectionUrls is not defined. Ensure sectionUrls is defined in home.html.');
        return;
      }
      const url = sectionUrls[sectionClass];
      if (!url) {
        console.error(`No URL found for section: ${sectionClass}. Check sectionUrls configuration.`);
        const targetSection = document.querySelector(`.${sectionClass}`);
        if (targetSection) {
          targetSection.style.display = 'block';
          targetSection.innerHTML = '<p>Section not configured. Please contact support.</p>';
        }
        return;
      }
      const targetSection = document.querySelector(`.${sectionClass}`);
      if (targetSection) {
        targetSection.style.display = 'block';
        loadSection(sectionClass, url);
      }
    });
  });

  const defaultLink = document.querySelector('.sidebar-menu a.active');
  if (defaultLink) {
    const sectionClass = defaultLink.getAttribute('data-section');
    if (!sectionUrls) {
      console.error('sectionUrls is not defined. Ensure sectionUrls is defined in home.html.');
    } else {
      const url = sectionUrls[sectionClass];
      if (!url) {
        console.error(`No URL found for section: ${sectionClass}. Check sectionUrls configuration.`);
      } else {
        const targetSection = document.querySelector(`.${sectionClass}`);
        if (targetSection) {
          targetSection.style.display = 'block';
          loadSection(sectionClass, url);
        }
      }
    }
  }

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
        window.location.href = data.redirect_url || '/seller/';
      })
      .catch(error => {
        console.error('Error stopping live:', error);
        window.location.href = '/seller/';
      });
  };

  window.openUpdateModal = function (itemId) {
    if (typeof bootstrap === 'undefined') {
      console.error('Bootstrap library is not defined. Ensure Bootstrap is included.');
      return;
    }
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

        // Attach submitStatusForm listener after modal content is loaded
        const submitStatusForm = document.getElementById('submitStatusForm');
        if (submitStatusForm) {
          submitStatusForm.addEventListener('click', function () {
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
                  if (statusCell) statusCell.textContent = data.new_status;
                  if (data.new_status === 'Cancelled' && updateButton) {
                    updateButton.disabled = true;
                    updateButton.textContent = 'Cancelled';
                    updateButton.classList.add('btn-cancelled');
                    updateButton.removeAttribute('onclick');
                  }
                  const modal = bootstrap.Modal.getInstance(document.getElementById('updateStatusModal'));
                  modal.hide();
                  if (sectionUrls && sectionUrls['order-section']) {
                    loadSection('order-section', sectionUrls['order-section']);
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
        }
      })
      .catch(error => {
        console.error('Error fetching form:', error);
        modalBody.innerHTML = '<p>Error loading form. Please try again.</p>';
        modal.show();
      });

    document.getElementById('updateStatusModal').addEventListener('hidden.bs.modal', removeBackdrop);
  };

  window.openAddProductModal = function () {
  if (typeof bootstrap === 'undefined') {
    console.error('Bootstrap library is not defined. Ensure Bootstrap is included.');
    return;
  }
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

      // Attach submitAddProductForm listener after modal content is loaded
      const submitAddProductForm = document.getElementById('submitAddProductForm');
      if (submitAddProductForm) {
        // Define the handler function
        const handleFormSubmit = function () {
          const form = document.querySelector('#addProductModal form');
          const formData = new FormData(form);

          if (!sectionUrls || !sectionUrls['add-product']) {
            console.error('sectionUrls["add-product"] is not defined.');
            alert('Error: Unable to submit form due to missing URL configuration.');
            return;
          }

          // Disable the submit button to prevent multiple clicks
          submitAddProductForm.disabled = true;

          // Remove existing error messages
          const errorElements = form.querySelectorAll('.invalid-feedback');
          errorElements.forEach(element => element.remove());
          form.querySelectorAll('.form-control').forEach(input => input.classList.remove('is-invalid'));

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
                const modal = bootstrap.Modal.getInstance(document.getElementById('addProductModal'));
                modal.hide();
                form.reset(); // Reset the form to clear input fields
                if (sectionUrls && sectionUrls['product-section']) {
                  loadSection('product-section', sectionUrls['product-section']);
                }
              } else {
                if (data.errors) {
                  // Display form validation errors
                  for (const [field, errors] of Object.entries(data.errors)) {
                    const fieldElement = form.querySelector(`[name="${field}"]`);
                    if (fieldElement) {
                      const errorDiv = document.createElement('div');
                      errorDiv.className = 'invalid-feedback d-block';
                      errorDiv.innerHTML = errors.join('<br>');
                      fieldElement.parentNode.appendChild(errorDiv);
                      fieldElement.classList.add('is-invalid');
                    }
                  }
                } else {
                  alert('Error adding product: ' + (data.error || 'Unknown error'));
                }
              }
            })
            .catch(error => {
              console.error('Error submitting form:', error);
              alert('Error submitting form. Please try again.');
            })
            .finally(() => {
              submitAddProductForm.disabled = false; // Re-enable the button
            });
        };

        // Remove any existing listeners to prevent duplicates
        submitAddProductForm.removeEventListener('click', submitAddProductForm._handleFormSubmit);
        submitAddProductForm._handleFormSubmit = handleFormSubmit; // Store the handler for future removal
        submitAddProductForm.addEventListener('click', handleFormSubmit);
      }
    })
    .catch(error => {
      console.error('Error fetching form:', error);
      modalBody.innerHTML = '<p>Error loading form. Please try again.</p>';
      modal.show();
    });

  document.getElementById('addProductModal').addEventListener('hidden.bs.modal', removeBackdrop);
};

  window.openUpdateProductModal = function (productId) {
    if (typeof bootstrap === 'undefined') {
      console.error('Bootstrap library is not defined. Ensure Bootstrap is included.');
      return;
    }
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

        // Attach submitUpdateProductForm listener after modal content is loaded
        const submitUpdateProductForm = document.getElementById('submitUpdateProductForm');
        if (submitUpdateProductForm) {
          submitUpdateProductForm.addEventListener('click', function () {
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
                  
                  const modal = bootstrap.Modal.getInstance(document.getElementById('updateProductModal'));
                  modal.hide();
                  if (sectionUrls && sectionUrls['product-section']) {
                    loadSection('product-section', sectionUrls['product-section']);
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
        }
      })
      .catch(error => {
        console.error('Error fetching form:', error);
        modalBody.innerHTML = '<p>Error loading form. Please try again.</p>';
        modal.show();
      });

    document.getElementById('updateProductModal').addEventListener('hidden.bs.modal', removeBackdrop);
  };
});