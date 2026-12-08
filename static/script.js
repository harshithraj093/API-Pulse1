// ========================================
// API PULSE - MAIN JAVASCRIPT
// ========================================


// 1. Get HTML elements
const apiForm = document.getElementById("apiForm");
const methodInput = document.getElementById("method");
const urlInput = document.getElementById("url");
const bodyInput = document.getElementById("body");

const bodySection = document.getElementById("bodySection");
const testButton = document.getElementById("testButton");

const resultBox = document.getElementById("resultBox");
const resultContent = document.getElementById("resultContent");


// 2. Show request body only for POST
methodInput.addEventListener("change", function () {

    if (methodInput.value === "POST") {
        bodySection.classList.remove("hidden");
    } else {
        bodySection.classList.add("hidden");
    }

});


// 3. Create analytics chart
const chartElement = document.getElementById("testChart");

const testChart = new Chart(chartElement, {
    type: "doughnut",

    data: {
        labels: ["Passed", "Failed"],

        datasets: [{
            data: [
                Number(document.getElementById("passedTests").textContent),
                Number(document.getElementById("failedTests").textContent)
            ],

            backgroundColor: [
                "#22c55e",
                "#ef4444"
            ],

            borderWidth: 0
        }]
    },

    options: {
        responsive: true,
        maintainAspectRatio: false,

        plugins: {
            legend: {
                position: "bottom",
                labels: {
                    color: "#cbd5e1"
                }
            }
        }
    }
});


// 4. Update dashboard statistics
function updateDashboard(stats) {

    document.getElementById("totalTests").textContent =
        stats.total;

    document.getElementById("passedTests").textContent =
        stats.passed;

    document.getElementById("failedTests").textContent =
        stats.failed;

    document.getElementById("averageTime").textContent =
        stats.average;

    testChart.data.datasets[0].data = [
        stats.passed,
        stats.failed
    ];

    testChart.update();
}


// 5. Display API test result
function displayResult(data) {

    resultBox.classList.remove("hidden");

    const resultClass =
        data.result === "PASS" ? "result-pass" : "result-fail";

    resultContent.innerHTML = `
        <p class="${resultClass}">
            <strong>${data.result}</strong>
        </p>

        <p>Status Code: ${data.status_code ?? "No response"}</p>

        <p>Response Time: ${data.response_time} ms</p>

        <p>HTTP Method: ${data.method}</p>

        <h4>Response Body:</h4>

        <pre></pre>

        <h4>Error:</h4>

        <pre class="error-text"></pre>
    `;

    // Display API response safely as text
    const responsePre = resultContent.querySelector("pre");
    responsePre.textContent = data.response_body || "No response body";

    const errorPre = resultContent.querySelector(".error-text");
    errorPre.textContent = data.error_message || "No errors";
}


// 6. Run API test
apiForm.addEventListener("submit", async function (event) {

    event.preventDefault();

    const url = urlInput.value.trim();
    const method = methodInput.value;

    const body = bodyInput.value;

    testButton.disabled = true;
    testButton.textContent = "Testing API...";

    resultBox.classList.remove("hidden");
    resultContent.textContent = "Please wait. Running your API test...";

    try {

        const response = await fetch("/api/run", {

            method: "POST",

            headers: {
"Content-Type": "application/json",
"X-CSRFToken": document.querySelector(
    'meta[name="csrf-token"]'
).getAttribute("content")            },

            body: JSON.stringify({
                url: url,
                method: method,
                body: body
            })

        });

        const data = await response.json();

        if (!response.ok) {
            throw new Error(data.error || "Unable to run API test");
        }

        // Display test result
        displayResult(data);

        // Update statistics
        updateDashboard(data.stats);

        // Refresh page after a short delay to show history
        setTimeout(function () {
            window.location.reload();
        }, 1500);

    } catch (error) {

        resultBox.classList.remove("hidden");

        resultContent.innerHTML = "";

        const errorMessage = document.createElement("p");
        errorMessage.className = "result-fail";
        errorMessage.textContent = "Error: " + error.message;

        resultContent.appendChild(errorMessage);

    } finally {

        testButton.disabled = false;
        testButton.textContent = "Run API Test →";

    }

});


// 7. Initial request body visibility
if (methodInput.value === "POST") {
    bodySection.classList.remove("hidden");
} else {
    bodySection.classList.add("hidden");
}

console.log("API Pulse JavaScript loaded successfully!");