document.addEventListener('DOMContentLoaded', function() {
    const form = document.getElementById('simForm');
    const loader = document.getElementById('loader');
    const errorDiv = document.getElementById('error');
    const runBtn = document.getElementById('runBtn');
    const tierWidthInput = document.getElementById('tier_width');

    let pnlChart, priceChart, gainsChart, revenueChart, bondingCurveChart;

    function fetchAndRenderBondingCurve() {
        const tierWidth = tierWidthInput.value;
        fetch(`/bonding-curve?tier_width=${tierWidth}`)
            .then(response => response.json())
            .then(data => {
                renderBondingCurveChart(data);
            }).catch(error => {
                console.error('Error fetching bonding curve data:', error);
            });
    }

    tierWidthInput.addEventListener('change', fetchAndRenderBondingCurve);
    fetchAndRenderBondingCurve(); // Initial load

    form.addEventListener('submit', function(e) {
        e.preventDefault();
        
        loader.style.display = 'block';
        errorDiv.style.display = 'none';
        runBtn.disabled = true;
        runBtn.textContent = 'Running...';

        const formData = new FormData(form);

        fetch('/run', {
            method: 'POST',
            body: formData
        })
        .then(response => {
            if (!response.ok) {
                return response.json().then(err => { throw new Error(err.error || 'Network response was not ok.') });
            }
            return response.json();
        })
        .then(data => {
            loader.style.display = 'none';
            runBtn.disabled = false;
            runBtn.textContent = 'Run Simulation';
            renderSimulationCharts(data);
        })
        .catch(error => {
            loader.style.display = 'none';
            runBtn.disabled = false;
            runBtn.textContent = 'Run Simulation';
            errorDiv.textContent = 'An error occurred: ' + error.message;
            errorDiv.style.display = 'block';
            console.error('There has been a problem with your fetch operation:', error);
        });
    });

    function renderBondingCurveChart(data) {
        if (bondingCurveChart) bondingCurveChart.destroy();
        bondingCurveChart = new Chart(document.getElementById('bondingCurveChart'), {
            type: 'line',
            data: {
                labels: data.supply,
                datasets: [{
                    label: 'Ask Price',
                    data: data.price,
                    borderColor: 'rgba(153, 102, 255, 1)',
                    stepped: true,
                    fill: false,
                    pointRadius: 0,
                }]
            },
            options: {
                responsive: true,
                title: { display: true, text: 'Initial Bonding Curve (Price vs Supply)' },
                scales: {
                    xAxes: [{ type: 'linear', position: 'bottom', scaleLabel: { display: true, labelString: 'Supply' } }],
                    yAxes: [{ scaleLabel: { display: true, labelString: 'Price (USDC)' } }]
                }
            }
        });
    }

    function renderSimulationCharts(data) {

        // Price Chart
        const priceData = {
            labels: data.time,
            datasets: [
                {
                    label: 'Floor Price',
                    data: data.floor_price,
                    borderColor: 'rgba(255, 159, 64, 1)',
                    borderWidth: 2,
                    fill: false
                },
                {
                    label: 'Market Price',
                    data: data.market_price,
                    borderColor: 'rgba(153, 102, 255, 1)',
                    borderWidth: 2,
                    fill: false
                }
            ]
        };
        if (priceChart) priceChart.destroy();
        priceChart = new Chart(document.getElementById('priceChart'), {
            type: 'line',
            data: priceData,
            options: {
                responsive: true,
                title: { display: true, text: 'Floor and Market Price' }
            }
        });


        // Gains Chart
        const floor_gain = data.floor_price.map(p => data.floor_price[0] > 0 ? ((p / data.floor_price[0]) - 1) * 100 : 0);
        const staker_gains = data.staking_rewards_pool;
        const gainsData = {
            labels: data.time,
            datasets: [
                {
                    label: 'Floor Price Gain (%)',
                    data: floor_gain,
                    borderColor: 'rgba(255, 206, 86, 1)',
                    yAxisID: 'y-axis-percent'
                },
                {
                    label: 'Staker Rewards (USDC)',
                    data: staker_gains,
                    borderColor: 'rgba(54, 162, 235, 1)',
                    backgroundColor: 'rgba(54, 162, 235, 0.2)',
                    fill: false,
                    tension: 0.1,
                    yAxisID: 'y-axis-usdc'
                }
            ]
        };
        if (gainsChart) gainsChart.destroy();
        gainsChart = new Chart(document.getElementById('gainsChart'), {
            type: 'line',
            data: gainsData,
            options: {
                responsive: true,
                title: { display: true, text: 'Absolute Gains' },
                scales: {
                    yAxes: [{
                        id: 'y-axis-percent',
                        type: 'linear',
                        position: 'left',
                        ticks: { callback: function(value) { return value.toFixed(1) + "%" } }
                    }, {
                        id: 'y-axis-usdc',
                        type: 'linear',
                        position: 'right',
                        ticks: { callback: function(value) { return '$' + value.toLocaleString() } }
                    }]
                }
            }
        });

        // PNL Chart
        const pnlData = {
            labels: data.time,
            datasets: [
                {
                    label: 'Looper PNL (Mean)',
                    data: data.looper_pnl_mean,
                    borderColor: 'rgba(54, 162, 235, 1)',
                    backgroundColor: 'rgba(54, 162, 235, 0.2)',
                    fill: false,
                    tension: 0.1
                },
                {
                    label: 'Hodler PNL (Mean)',
                    data: data.hodler_pnl_mean,
                    borderColor: 'rgba(75, 192, 192, 1)',
                    backgroundColor: 'rgba(75, 192, 192, 0.2)',
                    fill: false,
                    tension: 0.1
                },
                {
                    label: 'Arb_bot PNL (Mean)',
                    data: data.arb_bot_pnl_mean,
                    borderColor: 'rgba(255, 99, 132, 1)',
                    backgroundColor: 'rgba(255, 99, 132, 0.2)',
                    fill: false,
                    tension: 0.1
                }
            ]
        };
        if (pnlChart) pnlChart.destroy();
        pnlChart = new Chart(document.getElementById('pnlChart'), {
            type: 'line',
            data: pnlData,
            options: {
                responsive: true,
                title: { display: true, text: 'Agent PnL (Mean)' }
            }
        });

    }
}); 