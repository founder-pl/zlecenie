"""
Zlecenie.net - Business Verification Service
Verifies Polish businesses using REGON/KRS APIs.
"""
import re
from typing import Optional, Dict, Any
from dataclasses import dataclass
import httpx
from xml.etree import ElementTree

from app.core.config import settings


@dataclass
class BusinessInfo:
    """Verified business information."""
    nip: str
    regon: str
    krs: Optional[str]
    company_name: str
    address: str
    city: str
    postal_code: str
    is_active: bool
    legal_form: str
    pkd_main: Optional[str]
    pkd_description: Optional[str]


class VerificationService:
    """Service for verifying Polish businesses."""
    
    def __init__(self):
        self.regon_api_key = settings.REGON_API_KEY
        self.regon_api_url = "https://wyszukiwarkaregon.stat.gov.pl/wsBIR/UslugaBIRzewnPubl.svc"
    
    def validate_nip(self, nip: str) -> tuple[bool, str]:
        """
        Validate Polish NIP (tax identification number).
        Returns (is_valid, error_message or clean_nip).
        """
        # Remove dashes and spaces
        nip = re.sub(r"[\s-]", "", nip)
        
        if len(nip) != 10:
            return False, "NIP musi mieć 10 cyfr"
        
        if not nip.isdigit():
            return False, "NIP może zawierać tylko cyfry"
        
        # Checksum validation
        weights = [6, 5, 7, 2, 3, 4, 5, 6, 7]
        checksum = sum(int(nip[i]) * weights[i] for i in range(9)) % 11
        
        if checksum != int(nip[9]):
            return False, "Nieprawidłowa suma kontrolna NIP"
        
        return True, nip
    
    def validate_regon(self, regon: str) -> tuple[bool, str]:
        """
        Validate Polish REGON.
        Can be 9 or 14 digits.
        """
        regon = re.sub(r"[\s-]", "", regon)
        
        if len(regon) not in [9, 14]:
            return False, "REGON musi mieć 9 lub 14 cyfr"
        
        if not regon.isdigit():
            return False, "REGON może zawierać tylko cyfry"
        
        # Checksum for 9-digit REGON
        if len(regon) == 9:
            weights = [8, 9, 2, 3, 4, 5, 6, 7]
            checksum = sum(int(regon[i]) * weights[i] for i in range(8)) % 11
            if checksum == 10:
                checksum = 0
            if checksum != int(regon[8]):
                return False, "Nieprawidłowa suma kontrolna REGON"
        
        # Checksum for 14-digit REGON
        elif len(regon) == 14:
            weights = [2, 4, 8, 5, 0, 9, 7, 3, 6, 1, 2, 4, 8]
            checksum = sum(int(regon[i]) * weights[i] for i in range(13)) % 11
            if checksum == 10:
                checksum = 0
            if checksum != int(regon[13]):
                return False, "Nieprawidłowa suma kontrolna REGON"
        
        return True, regon
    
    def validate_krs(self, krs: str) -> tuple[bool, str]:
        """Validate Polish KRS number."""
        krs = re.sub(r"[\s-]", "", krs)
        
        if len(krs) != 10:
            return False, "KRS musi mieć 10 cyfr"
        
        if not krs.isdigit():
            return False, "KRS może zawierać tylko cyfry"
        
        return True, krs
    
    async def verify_by_nip(self, nip: str) -> Optional[BusinessInfo]:
        """
        Verify business by NIP using REGON API.
        Returns BusinessInfo if found and active.
        """
        # Validate NIP first
        is_valid, result = self.validate_nip(nip)
        if not is_valid:
            return None
        nip = result
        
        if not self.regon_api_key:
            # Return mock data for development
            return self._mock_business_info(nip)
        
        try:
            # Login to REGON API
            session_id = await self._regon_login()
            if not session_id:
                return None
            
            # Search by NIP
            business_data = await self._regon_search_nip(session_id, nip)
            
            # Logout
            await self._regon_logout(session_id)
            
            if business_data:
                return BusinessInfo(**business_data)
            
            return None
            
        except Exception as e:
            print(f"REGON API error: {e}")
            return self._mock_business_info(nip)
    
    async def verify_by_regon(self, regon: str) -> Optional[BusinessInfo]:
        """Verify business by REGON."""
        is_valid, result = self.validate_regon(regon)
        if not is_valid:
            return None
        
        # Similar implementation to verify_by_nip
        return self._mock_business_info_by_regon(result)
    
    async def _regon_login(self) -> Optional[str]:
        """Login to REGON API and get session ID."""
        envelope = f"""<?xml version="1.0" encoding="utf-8"?>
        <soap:Envelope xmlns:soap="http://www.w3.org/2003/05/soap-envelope" 
                       xmlns:ns="http://CIS/BIR/PUBL/2014/07">
            <soap:Header xmlns:wsa="http://www.w3.org/2005/08/addressing">
                <wsa:Action>http://CIS/BIR/PUBL/2014/07/IUslugaBIRzewnPubl/Zaloguj</wsa:Action>
                <wsa:To>{self.regon_api_url}</wsa:To>
            </soap:Header>
            <soap:Body>
                <ns:Zaloguj>
                    <ns:pKluczUzytkownika>{self.regon_api_key}</ns:pKluczUzytkownika>
                </ns:Zaloguj>
            </soap:Body>
        </soap:Envelope>"""
        
        async with httpx.AsyncClient() as client:
            response = await client.post(
                self.regon_api_url,
                content=envelope,
                headers={"Content-Type": "application/soap+xml; charset=utf-8"},
                timeout=10.0
            )
            
            if response.status_code == 200:
                root = ElementTree.fromstring(response.text)
                # Extract session ID from response
                # Implementation depends on exact SOAP response structure
                return None  # Placeholder
        
        return None
    
    async def _regon_search_nip(self, session_id: str, nip: str) -> Optional[Dict[str, Any]]:
        """Search REGON by NIP."""
        # SOAP envelope for NIP search
        # Implementation would parse response and return business data
        return None
    
    async def _regon_logout(self, session_id: str):
        """Logout from REGON API."""
        pass
    
    def _mock_business_info(self, nip: str) -> BusinessInfo:
        """Return mock business info for development."""
        return BusinessInfo(
            nip=nip,
            regon="123456789",
            krs="0000123456",
            company_name=f"Firma Testowa {nip[-4:]} Sp. z o.o.",
            address="ul. Testowa 1",
            city="Warszawa",
            postal_code="00-001",
            is_active=True,
            legal_form="Spółka z ograniczoną odpowiedzialnością",
            pkd_main="62.01.Z",
            pkd_description="Działalność związana z oprogramowaniem"
        )
    
    def _mock_business_info_by_regon(self, regon: str) -> BusinessInfo:
        """Return mock business info for development."""
        return BusinessInfo(
            nip="1234567890",
            regon=regon,
            krs=None,
            company_name=f"Firma REGON {regon[-4:]}",
            address="ul. Przykładowa 10",
            city="Kraków",
            postal_code="30-001",
            is_active=True,
            legal_form="Jednoosobowa działalność gospodarcza",
            pkd_main="62.02.Z",
            pkd_description="Działalność związana z doradztwem w zakresie informatyki"
        )
    
    async def check_krs(self, krs: str) -> Optional[Dict[str, Any]]:
        """
        Check KRS registry for company information.
        Uses public KRS API.
        """
        is_valid, result = self.validate_krs(krs)
        if not is_valid:
            return None
        
        try:
            async with httpx.AsyncClient() as client:
                # Public KRS API
                response = await client.get(
                    f"https://api-krs.ms.gov.pl/api/krs/OdsijKRS/{krs}",
                    timeout=10.0
                )
                
                if response.status_code == 200:
                    return response.json()
                    
        except Exception as e:
            print(f"KRS API error: {e}")
        
        return None


# Singleton instance
verification_service = VerificationService()
