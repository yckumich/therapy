const foursquares = document.querySelector(".toggle-btn");

foursquares.addEventListener("click", function () {
  document.querySelector("#sidebar").classList.toggle("expand");
});